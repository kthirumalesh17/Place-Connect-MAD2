"""
REST API blueprint — thin wrappers that re-use the same DB logic.
All routes return JSON.
"""
from functools import wraps
from flask import Blueprint, jsonify, request, current_app
from flask_login import login_required, current_user
from models import get_db
from cache import cache_get, cache_set

api_bp = Blueprint("api", __name__)


def api_admin_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if current_user.role != "admin":
            return jsonify({"error": "Admin access required."}), 403
        return f(*args, **kwargs)
    return decorated_function


def api_login_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        return f(*args, **kwargs)
    return decorated_function


@api_bp.route("/students", methods=["GET"])
@api_admin_required
def get_students():
    conn = get_db(current_app)
    cursor = conn.cursor()
    search = request.args.get("q", "").strip()
    if search:
        like = f"%{search}%"
        cursor.execute("""
            SELECT s.*, u.email, u.is_active
            FROM students s JOIN users u ON s.user_id = u.id
            WHERE s.name LIKE ? OR s.roll_number LIKE ? OR s.department LIKE ?
            ORDER BY s.name
        """, (like, like, like))
    else:
        cursor.execute("""
            SELECT s.*, u.email, u.is_active
            FROM students s JOIN users u ON s.user_id = u.id
            ORDER BY s.name
        """)
    students = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify({"students": students, "count": len(students)})


@api_bp.route("/companies", methods=["GET"])
@api_admin_required
def get_companies():
    conn = get_db(current_app)
    cursor = conn.cursor()
    status = request.args.get("status")
    if status and status in ("pending", "approved", "rejected"):
        cursor.execute("""
            SELECT c.*, u.email, u.is_active
            FROM companies c JOIN users u ON c.user_id = u.id
            WHERE c.approval_status = ?
            ORDER BY c.name
        """, (status,))
    else:
        cursor.execute("""
            SELECT c.*, u.email, u.is_active
            FROM companies c JOIN users u ON c.user_id = u.id
            ORDER BY c.name
        """)
    companies = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify({"companies": companies, "count": len(companies)})


@api_bp.route("/drives", methods=["GET"])
@api_login_required
def get_drives():
    conn = get_db(current_app)
    cursor = conn.cursor()
    status = request.args.get("status", "approved")
    cursor.execute("""
        SELECT pd.*, c.name as company_name,
               (SELECT COUNT(*) FROM applications WHERE drive_id = pd.id) as application_count
        FROM placement_drives pd
        JOIN companies c ON pd.company_id = c.id
        WHERE pd.status = ?
        ORDER BY pd.created_at DESC
    """, (status,))
    drives = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify({"drives": drives, "count": len(drives)})


@api_bp.route("/drives/<int:drive_id>/applications", methods=["GET"])
@api_login_required
def get_drive_applications(drive_id):
    conn = get_db(current_app)
    cursor = conn.cursor()
    if current_user.role == "company":
        cursor.execute("""
            SELECT pd.id FROM placement_drives pd
            JOIN companies c ON pd.company_id = c.id
            WHERE pd.id = ? AND c.user_id = ?
        """, (drive_id, current_user.id))
        if not cursor.fetchone():
            conn.close()
            return jsonify({"error": "Access denied."}), 403
    elif current_user.role != "admin":
        conn.close()
        return jsonify({"error": "Access denied."}), 403

    cursor.execute("""
        SELECT a.*, s.name as student_name, s.roll_number, s.department,
               s.cgpa, s.phone, u.email
        FROM applications a
        JOIN students s ON a.student_id = s.id
        JOIN users u ON s.user_id = u.id
        WHERE a.drive_id = ?
        ORDER BY a.application_date DESC
    """, (drive_id,))
    applications = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify({"drive_id": drive_id, "applications": applications, "count": len(applications)})


@api_bp.route("/drives/<int:drive_id>/apply", methods=["POST"])
@api_login_required
def api_apply_drive(drive_id):
    if current_user.role != "student":
        return jsonify({"error": "Only students can apply."}), 403
    conn = get_db(current_app)
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM students WHERE user_id = ?", (current_user.id,))
    student = cursor.fetchone()
    if not student:
        conn.close()
        return jsonify({"error": "Student profile not found."}), 404
    cursor.execute("SELECT id FROM placement_drives WHERE id = ? AND status = 'approved'", (drive_id,))
    if not cursor.fetchone():
        conn.close()
        return jsonify({"error": "Drive not found or not accepting applications."}), 404
    cursor.execute("SELECT id FROM applications WHERE student_id = ? AND drive_id = ?", (student["id"], drive_id))
    if cursor.fetchone():
        conn.close()
        return jsonify({"error": "Already applied to this drive."}), 409
    try:
        cursor.execute("INSERT INTO applications (student_id, drive_id) VALUES (?, ?)", (student["id"], drive_id))
        conn.commit()
        return jsonify({"message": "Application submitted.", "application_id": cursor.lastrowid}), 201
    except Exception:
        conn.rollback()
        return jsonify({"error": "Failed to submit application."}), 500
    finally:
        conn.close()


@api_bp.route("/stats", methods=["GET"])
@api_admin_required
def get_stats():
    cached = cache_get("api_stats")
    if cached:
        return jsonify(cached)

    conn = get_db(current_app)
    cursor = conn.cursor()
    stats = {}
    cursor.execute("SELECT COUNT(*) as count FROM students")
    stats["total_students"] = cursor.fetchone()["count"]
    cursor.execute("SELECT COUNT(*) as count FROM companies")
    stats["total_companies"] = cursor.fetchone()["count"]
    cursor.execute("SELECT COUNT(*) as count FROM placement_drives")
    stats["total_drives"] = cursor.fetchone()["count"]
    cursor.execute("SELECT COUNT(*) as count FROM applications")
    stats["total_applications"] = cursor.fetchone()["count"]
    cursor.execute("SELECT COUNT(*) as count FROM applications WHERE status = 'selected'")
    stats["students_placed"] = cursor.fetchone()["count"]
    cursor.execute("SELECT status, COUNT(*) as count FROM applications GROUP BY status")
    stats["application_status_breakdown"] = {row["status"]: row["count"] for row in cursor.fetchall()}
    conn.close()
    cache_set("api_stats", stats, expire=600)
    return jsonify(stats)
