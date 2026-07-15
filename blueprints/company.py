import csv
import io
from functools import wraps
from flask import Blueprint, jsonify, request, current_app, abort, Response
from flask_login import login_required, current_user
from models import get_db
from cache import cache_delete, cache_clear_pattern, CacheManager

company_bp = Blueprint("company", __name__)


def company_required(f):
    """Decorator to restrict access to approved company users only."""
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != "company":
            return jsonify({"error": "Company access required."}), 403
        conn = get_db(current_app)
        cursor = conn.cursor()
        cursor.execute("SELECT approval_status FROM companies WHERE user_id = ?", (current_user.id,))
        company = cursor.fetchone()
        conn.close()
        if not company or company["approval_status"] != "approved":
            return jsonify({"error": "Your company account is not yet approved by the admin."}), 403
        return f(*args, **kwargs)
    return decorated_function


def _get_company(user_id):
    conn = get_db(current_app)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM companies WHERE user_id = ?", (user_id,))
    company = cursor.fetchone()
    conn.close()
    return company


@company_bp.route("/dashboard")
@company_required
def dashboard():
    company = _get_company(current_user.id)
    conn = get_db(current_app)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) as count FROM placement_drives WHERE company_id = ?", (company["id"],))
    total_drives = cursor.fetchone()["count"]

    cursor.execute("""
        SELECT COUNT(*) as count FROM applications a
        JOIN placement_drives pd ON a.drive_id = pd.id
        WHERE pd.company_id = ?
    """, (company["id"],))
    total_applications = cursor.fetchone()["count"]

    cursor.execute("""
        SELECT COUNT(*) as count FROM applications a
        JOIN placement_drives pd ON a.drive_id = pd.id
        WHERE pd.company_id = ? AND a.status = 'selected'
    """, (company["id"],))
    selected_count = cursor.fetchone()["count"]

    cursor.execute("""
        SELECT COUNT(*) as count FROM placement_drives
        WHERE company_id = ? AND status = 'approved'
    """, (company["id"],))
    active_drives = cursor.fetchone()["count"]

    cursor.execute("""
        SELECT pd.job_title, COUNT(a.id) as app_count
        FROM placement_drives pd
        LEFT JOIN applications a ON pd.id = a.drive_id
        WHERE pd.company_id = ?
        GROUP BY pd.id ORDER BY app_count DESC
    """, (company["id"],))
    chart_data = [dict(r) for r in cursor.fetchall()]

    cursor.execute("""
        SELECT pd.*, (SELECT COUNT(*) FROM applications WHERE drive_id = pd.id) as app_count
        FROM placement_drives pd
        WHERE pd.company_id = ?
        ORDER BY pd.created_at DESC LIMIT 5
    """, (company["id"],))
    recent_drives = [dict(r) for r in cursor.fetchall()]

    conn.close()
    return jsonify({
        "company": dict(company),
        "total_drives": total_drives,
        "total_applications": total_applications,
        "selected_count": selected_count,
        "active_drives": active_drives,
        "chart_data": chart_data,
        "recent_drives": recent_drives,
    }), 200


@company_bp.route("/profile", methods=["GET"])
@company_required
def get_profile():
    company = _get_company(current_user.id)
    return jsonify({"company": dict(company)}), 200


@company_bp.route("/profile", methods=["PUT"])
@company_required
def update_profile():
    data = request.get_json(force=True, silent=True) or {}
    conn = get_db(current_app)
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE companies SET name=?, description=?, website=?, hr_name=?, hr_email=?, hr_phone=?
        WHERE user_id = ?
    """, (
        data.get("name"), data.get("description"), data.get("website"),
        data.get("hr_name"), data.get("hr_email"), data.get("hr_phone"),
        current_user.id,
    ))
    conn.commit()
    conn.close()
    return jsonify({"message": "Company profile updated successfully."}), 200


@company_bp.route("/drives")
@company_required
def drives():
    company = _get_company(current_user.id)
    conn = get_db(current_app)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT pd.*, (SELECT COUNT(*) FROM applications WHERE drive_id = pd.id) as app_count
        FROM placement_drives pd
        WHERE pd.company_id = ?
        ORDER BY pd.created_at DESC
    """, (company["id"],))
    drives = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({"drives": drives, "count": len(drives)}), 200


@company_bp.route("/drives", methods=["POST"])
@company_required
def create_drive():
    company = _get_company(current_user.id)
    data = request.get_json(force=True, silent=True) or {}
    required = ["job_title", "job_description", "package_lpa", "application_deadline"]
    for field in required:
        if not data.get(field):
            return jsonify({"error": f"{field} is required."}), 400

    try:
        min_cgpa = float(data.get("min_cgpa", 0.0) or 0.0)
        package_lpa = float(data["package_lpa"])
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid numeric values."}), 400

    conn = get_db(current_app)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO placement_drives (company_id, job_title, job_description, package_lpa,
                                     eligibility_criteria, eligible_departments, min_cgpa,
                                     eligible_year, application_deadline)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        company["id"], data["job_title"], data["job_description"], package_lpa,
        data.get("eligibility_criteria", ""),
        data.get("eligible_departments", "All"),
        min_cgpa,
        data.get("eligible_year", "All"),
        data["application_deadline"],
    ))
    conn.commit()
    drive_id = cursor.lastrowid
    conn.close()
    return jsonify({"message": "Placement drive created! Waiting for admin approval.", "drive_id": drive_id}), 201


@company_bp.route("/drives/<int:drive_id>", methods=["PUT"])
@company_required
def edit_drive(drive_id):
    company = _get_company(current_user.id)
    conn = get_db(current_app)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM placement_drives WHERE id = ? AND company_id = ?", (drive_id, company["id"]))
    drive = cursor.fetchone()
    if not drive:
        conn.close()
        return jsonify({"error": "Drive not found."}), 404

    data = request.get_json(force=True, silent=True) or {}
    try:
        min_cgpa = float(data.get("min_cgpa", 0.0) or 0.0)
        package_lpa = float(data.get("package_lpa", drive["package_lpa"]))
    except (ValueError, TypeError):
        conn.close()
        return jsonify({"error": "Invalid numeric values."}), 400

    cursor.execute("""
        UPDATE placement_drives
        SET job_title=?, job_description=?, package_lpa=?, eligibility_criteria=?,
            eligible_departments=?, min_cgpa=?, eligible_year=?, application_deadline=?
        WHERE id = ? AND company_id = ?
    """, (
        data.get("job_title", drive["job_title"]),
        data.get("job_description", drive["job_description"]),
        package_lpa,
        data.get("eligibility_criteria", drive["eligibility_criteria"]),
        data.get("eligible_departments", drive["eligible_departments"]),
        min_cgpa,
        data.get("eligible_year", drive["eligible_year"]),
        data.get("application_deadline", drive["application_deadline"]),
        drive_id, company["id"],
    ))
    conn.commit()
    conn.close()
    CacheManager.invalidate_drives_cache()
    CacheManager.invalidate_applications_cache()
    return jsonify({"message": "Drive updated successfully."}), 200


@company_bp.route("/drives/<int:drive_id>/close", methods=["POST"])
@company_required
def close_drive(drive_id):
    company = _get_company(current_user.id)
    conn = get_db(current_app)
    cursor = conn.cursor()
    cursor.execute("UPDATE placement_drives SET status = 'closed' WHERE id = ? AND company_id = ?", (drive_id, company["id"]))
    conn.commit()
    conn.close()
    return jsonify({"message": "Drive closed successfully."}), 200


@company_bp.route("/drives/<int:drive_id>/applications")
@company_required
def applications(drive_id):
    company = _get_company(current_user.id)
    conn = get_db(current_app)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM placement_drives WHERE id = ? AND company_id = ?", (drive_id, company["id"]))
    drive = cursor.fetchone()
    if not drive:
        conn.close()
        return jsonify({"error": "Drive not found."}), 404

    cursor.execute("""
        SELECT a.*, s.name as student_name, s.roll_number, s.department,
               s.cgpa, s.phone, s.resume_path, u.email
        FROM applications a
        JOIN students s ON a.student_id = s.id
        JOIN users u ON s.user_id = u.id
        WHERE a.drive_id = ?
        ORDER BY a.application_date DESC
    """, (drive_id,))
    apps = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({"drive": dict(drive), "applications": apps, "count": len(apps)}), 200


@company_bp.route("/applications/<int:app_id>", methods=["PUT"])
@company_required
def update_application(app_id):
    data = request.get_json(force=True, silent=True) or {}
    new_status = data.get("status")
    if new_status not in ("in_progress", "shortlisted", "selected", "rejected"):
        return jsonify({"error": "Invalid status."}), 400

    company = _get_company(current_user.id)
    conn = get_db(current_app)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT a.*, pd.company_id FROM applications a
        JOIN placement_drives pd ON a.drive_id = pd.id
        WHERE a.id = ? AND pd.company_id = ?
    """, (app_id, company["id"]))
    application = cursor.fetchone()
    if not application:
        conn.close()
        return jsonify({"error": "Application not found."}), 404

    round_details = data.get("round_details", "").strip()
    interview_date = data.get("interview_date", "").strip()

    # Always save round_details and interview_date regardless of status
    cursor.execute(
        "UPDATE applications SET status=?, round_details=?, interview_date=? WHERE id=?",
        (new_status, round_details or None, interview_date or None, app_id)
    )

    conn.commit()
    conn.close()
    return jsonify({"message": f"Application status updated to {new_status.replace('_',' ').title()}."}), 200


@company_bp.route("/drives/<int:drive_id>/export-csv")
@company_required
def export_applications(drive_id):
    company = _get_company(current_user.id)
    conn = get_db(current_app)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM placement_drives WHERE id = ? AND company_id = ?", (drive_id, company["id"]))
    drive = cursor.fetchone()
    if not drive:
        conn.close()
        return jsonify({"error": "Drive not found."}), 404

    cursor.execute("""
        SELECT a.id, s.name as student_name, s.roll_number, s.department,
               s.cgpa, s.phone, u.email as student_email,
               a.status, a.round_details, a.interview_date, a.application_date
        FROM applications a
        JOIN students s ON a.student_id = s.id
        JOIN users u ON s.user_id = u.id
        WHERE a.drive_id = ?
        ORDER BY a.application_date DESC
    """, (drive_id,))
    apps = cursor.fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["App ID", "Student Name", "Roll Number", "Department", "CGPA", "Phone",
                     "Student Email", "Status", "Round Details", "Interview Date", "Applied On"])
    for app in apps:
        writer.writerow([
            app["id"], app["student_name"], app["roll_number"], app["department"],
            app["cgpa"], app["phone"], app["student_email"],
            app["status"].replace("_", " ").title(),
            app["round_details"] or "", app["interview_date"] or "",
            app["application_date"][:10] if app["application_date"] else ""
        ])
    output.seek(0)
    safe_title = drive["job_title"].replace(" ", "_").lower()[:30]
    return Response(output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment;filename={safe_title}_applications.csv"})
