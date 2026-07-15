import os
import csv
import io
from functools import wraps
from datetime import datetime
from flask import Blueprint, jsonify, request, current_app, Response
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from models import get_db
from cache import cache_delete, cache_clear_pattern
from celery_tasks import export_student_applications

student_bp = Blueprint("student", __name__)


def student_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != "student":
            return jsonify({"error": "Student access required."}), 403
        return f(*args, **kwargs)
    return decorated_function


def _get_student(user_id):
    conn = get_db(current_app)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM students WHERE user_id = ?", (user_id,))
    student = cursor.fetchone()
    conn.close()
    return student


def _allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in current_app.config["ALLOWED_EXTENSIONS"]


def _check_eligibility(student, drive):
    """Returns (eligible: bool, reason: str)"""
    eligible = True
    reason = ""

    if drive["min_cgpa"] and drive["min_cgpa"] > 0 and student["cgpa"]:
        if student["cgpa"] < drive["min_cgpa"]:
            eligible = False
            reason = f"Min CGPA: {drive['min_cgpa']}, yours: {student['cgpa']}"

    if eligible and drive["eligible_departments"] and drive["eligible_departments"].lower() != "all":
        allowed = [d.strip().lower() for d in drive["eligible_departments"].split(",")]
        if student["department"] and student["department"].lower() not in allowed:
            eligible = False
            reason = f"Dept {student['department']} not eligible"

    if eligible and drive["eligible_year"] and drive["eligible_year"].lower() != "all":
        allowed_years = [y.strip() for y in drive["eligible_year"].split(",")]
        if student["year_of_passing"] and str(student["year_of_passing"]) not in allowed_years:
            eligible = False
            reason = f"Only batch {drive['eligible_year']} eligible"

    return eligible, reason


@student_bp.route("/dashboard")
@student_required
def dashboard():
    student = _get_student(current_user.id)
    conn = get_db(current_app)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT pd.*, c.name as company_name,
               (SELECT id FROM applications WHERE student_id = ? AND drive_id = pd.id) as applied
        FROM placement_drives pd
        JOIN companies c ON pd.company_id = c.id
        WHERE pd.status = 'approved'
        ORDER BY pd.created_at DESC LIMIT 5
    """, (student["id"],))
    available_drives = [dict(r) for r in cursor.fetchall()]

    cursor.execute("""
        SELECT a.*, pd.job_title, pd.package_lpa, c.name as company_name
        FROM applications a
        JOIN placement_drives pd ON a.drive_id = pd.id
        JOIN companies c ON pd.company_id = c.id
        WHERE a.student_id = ?
        ORDER BY a.application_date DESC LIMIT 5
    """, (student["id"],))
    my_applications = [dict(r) for r in cursor.fetchall()]

    cursor.execute("SELECT COUNT(*) as count FROM applications WHERE student_id = ?", (student["id"],))
    total_applied = cursor.fetchone()["count"]
    cursor.execute("SELECT COUNT(*) as count FROM applications WHERE student_id = ? AND status = 'in_progress'", (student["id"],))
    in_progress = cursor.fetchone()["count"]
    cursor.execute("SELECT COUNT(*) as count FROM applications WHERE student_id = ? AND status = 'shortlisted'", (student["id"],))
    shortlisted = cursor.fetchone()["count"]
    cursor.execute("SELECT COUNT(*) as count FROM applications WHERE student_id = ? AND status = 'selected'", (student["id"],))
    selected = cursor.fetchone()["count"]
    cursor.execute("SELECT COUNT(*) as count FROM placement_drives WHERE status = 'approved'")
    total_drives = cursor.fetchone()["count"]
    conn.close()

    return jsonify({
        "student": dict(student),
        "available_drives": available_drives,
        "my_applications": my_applications,
        "stats": {
            "total_applied": total_applied,
            "in_progress": in_progress,
            "shortlisted": shortlisted,
            "selected": selected,
            "total_drives": total_drives,
        }
    }), 200


@student_bp.route("/profile", methods=["GET"])
@student_required
def get_profile():
    student = _get_student(current_user.id)
    return jsonify({"student": dict(student), "email": current_user.email}), 200


@student_bp.route("/profile", methods=["PUT"])
@student_required
def update_profile():
    student = _get_student(current_user.id)
    data = request.form if request.form else (request.get_json(force=True, silent=True) or {})
    resume_path = student["resume_path"]

    # Handle resume upload (multipart)
    if "resume" in request.files:
        file = request.files["resume"]
        if file and _allowed_file(file.filename):
            filename = secure_filename(f"{student['roll_number']}_{file.filename}")
            upload_dir = current_app.config["UPLOAD_FOLDER"]
            os.makedirs(upload_dir, exist_ok=True)
            filepath = os.path.join(upload_dir, filename)
            file.save(filepath)
            resume_path = f"uploads/resumes/{filename}"

    try:
        cgpa = float(data.get("cgpa", student["cgpa"]))
        year = int(data.get("year_of_passing", student["year_of_passing"]))
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid CGPA or year of passing."}), 400

    conn = get_db(current_app)
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE students
        SET name=?, roll_number=?, department=?, cgpa=?, phone=?, year_of_passing=?, resume_path=?
        WHERE user_id = ?
    """, (
        data.get("name", student["name"]),
        data.get("roll_number", student["roll_number"]),
        data.get("department", student["department"]),
        cgpa, data.get("phone", student["phone"]), year,
        resume_path, current_user.id,
    ))
    conn.commit()
    conn.close()
    return jsonify({"message": "Profile updated successfully."}), 200


@student_bp.route("/drives")
@student_required
def drives():
    student = _get_student(current_user.id)
    conn = get_db(current_app)
    cursor = conn.cursor()
    search_query = request.args.get("q", "").strip()

    if search_query:
        like_query = f"%{search_query}%"
        cursor.execute("""
            SELECT pd.*, c.name as company_name,
                   (SELECT id FROM applications WHERE student_id = ? AND drive_id = pd.id) as applied
            FROM placement_drives pd
            JOIN companies c ON pd.company_id = c.id
            WHERE pd.status = 'approved'
                  AND (pd.job_title LIKE ? OR c.name LIKE ? OR pd.job_description LIKE ?)
            ORDER BY pd.created_at DESC
        """, (student["id"], like_query, like_query, like_query))
    else:
        cursor.execute("""
            SELECT pd.*, c.name as company_name,
                   (SELECT id FROM applications WHERE student_id = ? AND drive_id = pd.id) as applied
            FROM placement_drives pd
            JOIN companies c ON pd.company_id = c.id
            WHERE pd.status = 'approved'
            ORDER BY pd.created_at DESC
        """, (student["id"],))

    drives_raw = cursor.fetchall()
    conn.close()

    drives = []
    for drive in drives_raw:
        drive_dict = dict(drive)
        drive_dict["deadline_passed"] = False
        if drive["application_deadline"]:
            try:
                deadline = datetime.strptime(drive["application_deadline"], "%Y-%m-%d").date()
                drive_dict["deadline_passed"] = datetime.now().date() > deadline
            except (ValueError, TypeError):
                pass

        drive_dict["eligibility_status"] = "unknown"
        drive_dict["eligibility_reason"] = ""
        if not drive["applied"] and not drive_dict["deadline_passed"]:
            eligible, reason = _check_eligibility(student, drive)
            drive_dict["eligibility_status"] = "eligible" if eligible else "ineligible"
            drive_dict["eligibility_reason"] = reason

        drives.append(drive_dict)

    return jsonify({"drives": drives, "count": len(drives)}), 200


@student_bp.route("/drives/<int:drive_id>/apply", methods=["POST"])
@student_required
def apply_drive(drive_id):
    student = _get_student(current_user.id)
    conn = get_db(current_app)
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM placement_drives WHERE id = ? AND status = 'approved'", (drive_id,))
    drive = cursor.fetchone()
    if not drive:
        conn.close()
        return jsonify({"error": "This drive is not available for applications."}), 404

    cursor.execute("SELECT id FROM applications WHERE student_id = ? AND drive_id = ?", (student["id"], drive_id))
    if cursor.fetchone():
        conn.close()
        return jsonify({"error": "You have already applied to this drive."}), 409

    eligible, reason = _check_eligibility(student, drive)
    if not eligible:
        conn.close()
        return jsonify({"error": f"You are not eligible: {reason}"}), 403

    # Check deadline
    if drive["application_deadline"]:
        try:
            deadline = datetime.strptime(drive["application_deadline"], "%Y-%m-%d").date()
            if datetime.now().date() > deadline:
                conn.close()
                return jsonify({"error": "Application deadline has passed."}), 400
        except (ValueError, TypeError):
            pass

    try:
        cursor.execute("INSERT INTO applications (student_id, drive_id) VALUES (?, ?)", (student["id"], drive_id))
        conn.commit()
        cache_clear_pattern("student_*")
        cache_delete(f"drive_applications_{drive_id}")
        return jsonify({"message": "Application submitted successfully!"}), 201
    except Exception:
        conn.rollback()
        return jsonify({"error": "Failed to submit application. Please try again."}), 500
    finally:
        conn.close()


@student_bp.route("/history")
@student_required
def history():
    student = _get_student(current_user.id)
    conn = get_db(current_app)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT a.*, pd.job_title, pd.package_lpa, pd.application_deadline,
               c.name as company_name
        FROM applications a
        JOIN placement_drives pd ON a.drive_id = pd.id
        JOIN companies c ON pd.company_id = c.id
        WHERE a.student_id = ?
        ORDER BY a.application_date DESC
    """, (student["id"],))
    applications = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({"applications": applications, "count": len(applications)}), 200


@student_bp.route("/export-applications", methods=["GET"])
@student_required
def export_applications_inline():
    """GET: immediate inline CSV download."""
    student = _get_student(current_user.id)
    conn = get_db(current_app)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT a.id, s.roll_number, s.name as student_name,
               c.name as company_name, pd.job_title, pd.package_lpa,
               a.status, a.application_date, pd.application_deadline
        FROM applications a
        JOIN students s ON a.student_id = s.id
        JOIN placement_drives pd ON a.drive_id = pd.id
        JOIN companies c ON pd.company_id = c.id
        WHERE a.student_id = ?
        ORDER BY a.application_date DESC
    """, (student["id"],))
    apps = cursor.fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["App ID", "Roll Number", "Student Name", "Company", "Job Title",
                     "Package (LPA)", "Status", "Applied Date", "Deadline"])
    for app in apps:
        writer.writerow([
            app["id"], app["roll_number"], app["student_name"],
            app["company_name"], app["job_title"], app["package_lpa"] or "N/A",
            app["status"], app["application_date"], app["application_deadline"]
        ])
    output.seek(0)
    return Response(output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=my_applications.csv"})


@student_bp.route("/export-applications/async", methods=["POST"])
@student_required
def export_applications_async():
    """POST: trigger async Celery export."""
    student = _get_student(current_user.id)
    task = export_student_applications.delay(student["id"], current_user.email)
    return jsonify({"message": "Export started.", "task_id": task.id}), 202


@student_bp.route("/export-status/<task_id>")
@student_required
def export_status(task_id):
    """Poll task status."""
    from celery.result import AsyncResult
    task_result = AsyncResult(task_id, app=export_student_applications.app)
    state = task_result.state
    info = {
        "task_id": task_id,
        "state": state,
        "download_ready": state == "SUCCESS",
        "message": {
            "PENDING": "Task is pending...",
            "STARTED": "Export in progress...",
            "SUCCESS": "Export complete! Check your email or download below.",
            "FAILURE": f"Export failed: {str(task_result.info)}",
        }.get(state, f"Status: {state}")
    }
    return jsonify(info), 200


@student_bp.route("/download-export/<task_id>")
@student_required
def download_export(task_id):
    """Download completed export."""
    from celery.result import AsyncResult
    task_result = AsyncResult(task_id, app=export_student_applications.app)
    if task_result.state != "SUCCESS":
        return jsonify({"error": "Export not ready or failed."}), 400
    csv_content = task_result.result
    return Response(csv_content, mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=applications_export.csv"})
