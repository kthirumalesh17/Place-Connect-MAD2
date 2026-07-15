import csv
import io
from functools import wraps
from flask import Blueprint, jsonify, request, current_app, abort, Response
from flask_login import login_required, current_user
from models import get_db
from cache import cache_get, cache_set, cache_delete, cache_clear_pattern

admin_bp = Blueprint("admin", __name__)


def admin_required(f):
    """Decorator to restrict access to admin users only."""
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != "admin":
            return jsonify({"error": "Admin access required."}), 403
        return f(*args, **kwargs)
    return decorated_function


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    cached_stats = cache_get("admin_dashboard_stats")
    if cached_stats:
        return jsonify(cached_stats), 200

    conn = get_db(current_app)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) as count FROM students")
    total_students = cursor.fetchone()["count"]

    cursor.execute("SELECT COUNT(*) as count FROM companies")
    total_companies = cursor.fetchone()["count"]

    cursor.execute("SELECT COUNT(*) as count FROM companies WHERE approval_status = 'pending'")
    pending_companies = cursor.fetchone()["count"]

    cursor.execute("SELECT COUNT(*) as count FROM placement_drives")
    total_drives = cursor.fetchone()["count"]

    cursor.execute("SELECT COUNT(*) as count FROM placement_drives WHERE status = 'pending'")
    pending_drives = cursor.fetchone()["count"]

    cursor.execute("SELECT COUNT(*) as count FROM applications")
    total_applications = cursor.fetchone()["count"]

    cursor.execute("SELECT COUNT(*) as count FROM applications WHERE status = 'selected'")
    placed_students = cursor.fetchone()["count"]

    cursor.execute("SELECT COUNT(*) as count FROM users WHERE is_active = 0")
    blacklisted_users = cursor.fetchone()["count"]

    cursor.execute("""
        SELECT pd.job_title, c.name as company_name, COUNT(a.id) as app_count
        FROM placement_drives pd
        LEFT JOIN applications a ON pd.id = a.drive_id
        LEFT JOIN companies c ON pd.company_id = c.id
        GROUP BY pd.id
        ORDER BY app_count DESC
        LIMIT 10
    """)
    drive_chart_data = [dict(r) for r in cursor.fetchall()]

    cursor.execute("""
        SELECT status, COUNT(*) as count
        FROM applications
        GROUP BY status
    """)
    status_chart_data = [dict(r) for r in cursor.fetchall()]

    cursor.execute("""
        SELECT a.id, a.status, a.application_date,
               s.name as student_name, pd.job_title, c.name as company_name
        FROM applications a
        JOIN students s ON a.student_id = s.id
        JOIN placement_drives pd ON a.drive_id = pd.id
        JOIN companies c ON pd.company_id = c.id
        ORDER BY a.application_date DESC
        LIMIT 5
    """)
    recent_applications = [dict(r) for r in cursor.fetchall()]

    conn.close()

    dashboard_stats = {
        "total_students": total_students,
        "total_companies": total_companies,
        "pending_companies": pending_companies,
        "total_drives": total_drives,
        "pending_drives": pending_drives,
        "total_applications": total_applications,
        "placed_students": placed_students,
        "blacklisted_users": blacklisted_users,
        "drive_chart_data": drive_chart_data,
        "status_chart_data": status_chart_data,
        "recent_applications": recent_applications,
    }
    cache_set("admin_dashboard_stats", dashboard_stats, expire=3600)
    return jsonify(dashboard_stats), 200


@admin_bp.route("/companies")
@admin_required
def companies():
    conn = get_db(current_app)
    cursor = conn.cursor()
    status_filter = request.args.get("status", "all")
    search_query = request.args.get("q", "").strip()

    if search_query:
        like_query = f"%{search_query}%"
        if status_filter != "all":
            cursor.execute("""
                SELECT c.*, u.email, u.is_active
                FROM companies c JOIN users u ON c.user_id = u.id
                WHERE c.approval_status = ? AND (c.name LIKE ? OR c.website LIKE ? OR u.email LIKE ?)
                ORDER BY c.name
            """, (status_filter, like_query, like_query, like_query))
        else:
            cursor.execute("""
                SELECT c.*, u.email, u.is_active
                FROM companies c JOIN users u ON c.user_id = u.id
                WHERE c.name LIKE ? OR c.website LIKE ? OR u.email LIKE ?
                ORDER BY c.name
            """, (like_query, like_query, like_query))
    else:
        if status_filter != "all":
            cursor.execute("""
                SELECT c.*, u.email, u.is_active
                FROM companies c JOIN users u ON c.user_id = u.id
                WHERE c.approval_status = ?
                ORDER BY c.id DESC
            """, (status_filter,))
        else:
            cursor.execute("""
                SELECT c.*, u.email, u.is_active
                FROM companies c JOIN users u ON c.user_id = u.id
                ORDER BY c.id DESC
            """)

    companies = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({"companies": companies, "count": len(companies)}), 200


@admin_bp.route("/companies/<int:company_id>/approve", methods=["POST"])
@admin_required
def approve_company(company_id):
    conn = get_db(current_app)
    cursor = conn.cursor()
    cursor.execute("UPDATE companies SET approval_status = 'approved' WHERE id = ?", (company_id,))
    conn.commit()
    conn.close()
    cache_delete("admin_dashboard_stats")
    cache_clear_pattern("admin_companies*")
    return jsonify({"message": "Company approved successfully."}), 200


@admin_bp.route("/companies/<int:company_id>/reject", methods=["POST"])
@admin_required
def reject_company(company_id):
    conn = get_db(current_app)
    cursor = conn.cursor()
    cursor.execute("UPDATE companies SET approval_status = 'rejected' WHERE id = ?", (company_id,))
    conn.commit()
    conn.close()
    cache_delete("admin_dashboard_stats")
    cache_clear_pattern("admin_companies*")
    return jsonify({"message": "Company rejected."}), 200


@admin_bp.route("/companies/<int:company_id>/blacklist", methods=["POST"])
@admin_required
def blacklist_company(company_id):
    conn = get_db(current_app)
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM companies WHERE id = ?", (company_id,))
    company = cursor.fetchone()
    if not company:
        conn.close()
        return jsonify({"error": "Company not found."}), 404
    cursor.execute("SELECT is_active FROM users WHERE id = ?", (company["user_id"],))
    user = cursor.fetchone()
    new_status = 0 if user["is_active"] else 1
    cursor.execute("UPDATE users SET is_active = ? WHERE id = ?", (new_status, company["user_id"]))
    conn.commit()
    conn.close()
    cache_delete("admin_dashboard_stats")
    cache_clear_pattern("admin_companies*")
    action = "blacklisted" if new_status == 0 else "unblacklisted"
    return jsonify({"message": f"Company {action} successfully.", "is_active": new_status}), 200


@admin_bp.route("/students")
@admin_required
def students():
    conn = get_db(current_app)
    cursor = conn.cursor()
    search_query = request.args.get("q", "").strip()

    if search_query:
        like_query = f"%{search_query}%"
        cursor.execute("""
            SELECT s.*, u.email, u.is_active
            FROM students s JOIN users u ON s.user_id = u.id
            WHERE s.name LIKE ? OR s.roll_number LIKE ? OR s.phone LIKE ?
                  OR s.department LIKE ? OR u.email LIKE ?
            ORDER BY s.name
        """, (like_query, like_query, like_query, like_query, like_query))
    else:
        cursor.execute("""
            SELECT s.*, u.email, u.is_active
            FROM students s JOIN users u ON s.user_id = u.id
            ORDER BY s.name
        """)

    students = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({"students": students, "count": len(students)}), 200


@admin_bp.route("/students/<int:student_id>/blacklist", methods=["POST"])
@admin_required
def blacklist_student(student_id):
    conn = get_db(current_app)
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM students WHERE id = ?", (student_id,))
    student = cursor.fetchone()
    if not student:
        conn.close()
        return jsonify({"error": "Student not found."}), 404
    cursor.execute("SELECT is_active FROM users WHERE id = ?", (student["user_id"],))
    user = cursor.fetchone()
    new_status = 0 if user["is_active"] else 1
    cursor.execute("UPDATE users SET is_active = ? WHERE id = ?", (new_status, student["user_id"]))
    conn.commit()
    conn.close()
    cache_delete("admin_dashboard_stats")
    cache_clear_pattern("admin_students*")
    action = "blacklisted" if new_status == 0 else "unblacklisted"
    return jsonify({"message": f"Student {action} successfully.", "is_active": new_status}), 200


@admin_bp.route("/drives")
@admin_required
def drives():
    conn = get_db(current_app)
    cursor = conn.cursor()
    status_filter = request.args.get("status", "all")

    if status_filter != "all":
        cursor.execute("""
            SELECT pd.*, c.name as company_name,
                   (SELECT COUNT(*) FROM applications WHERE drive_id = pd.id) as app_count
            FROM placement_drives pd JOIN companies c ON pd.company_id = c.id
            WHERE pd.status = ?
            ORDER BY pd.created_at DESC
        """, (status_filter,))
    else:
        cursor.execute("""
            SELECT pd.*, c.name as company_name,
                   (SELECT COUNT(*) FROM applications WHERE drive_id = pd.id) as app_count
            FROM placement_drives pd JOIN companies c ON pd.company_id = c.id
            ORDER BY pd.created_at DESC
        """)

    drives = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({"drives": drives, "count": len(drives)}), 200


@admin_bp.route("/drives/<int:drive_id>/approve", methods=["POST"])
@admin_required
def approve_drive(drive_id):
    conn = get_db(current_app)
    cursor = conn.cursor()
    cursor.execute("UPDATE placement_drives SET status = 'approved' WHERE id = ?", (drive_id,))
    conn.commit()
    conn.close()
    cache_delete("admin_dashboard_stats")
    cache_clear_pattern("admin_drives*")
    cache_clear_pattern("student_drives*")
    return jsonify({"message": "Drive approved successfully."}), 200


@admin_bp.route("/drives/<int:drive_id>/reject", methods=["POST"])
@admin_required
def reject_drive(drive_id):
    conn = get_db(current_app)
    cursor = conn.cursor()
    cursor.execute("UPDATE placement_drives SET status = 'closed' WHERE id = ?", (drive_id,))
    conn.commit()
    conn.close()
    cache_delete("admin_dashboard_stats")
    cache_clear_pattern("admin_drives*")
    cache_clear_pattern("student_drives*")
    return jsonify({"message": "Drive rejected and closed."}), 200


@admin_bp.route("/applications")
@admin_required
def applications():
    conn = get_db(current_app)
    cursor = conn.cursor()
    status_filter = request.args.get("status", "all")

    if status_filter != "all":
        cursor.execute("""
            SELECT a.*, s.name as student_name, s.roll_number,
                   pd.job_title, c.name as company_name
            FROM applications a
            JOIN students s ON a.student_id = s.id
            JOIN placement_drives pd ON a.drive_id = pd.id
            JOIN companies c ON pd.company_id = c.id
            WHERE a.status = ?
            ORDER BY a.application_date DESC
        """, (status_filter,))
    else:
        cursor.execute("""
            SELECT a.*, s.name as student_name, s.roll_number,
                   pd.job_title, c.name as company_name
            FROM applications a
            JOIN students s ON a.student_id = s.id
            JOIN placement_drives pd ON a.drive_id = pd.id
            JOIN companies c ON pd.company_id = c.id
            ORDER BY a.application_date DESC
        """)

    applications = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({"applications": applications, "count": len(applications)}), 200


@admin_bp.route("/applications/export")
@admin_required
def export_applications():
    conn = get_db(current_app)
    cursor = conn.cursor()
    status_filter = request.args.get("status", "all")
    query = """
        SELECT a.id, s.name as student_name, s.roll_number, s.department, s.cgpa, s.phone,
               u.email as student_email, pd.job_title, pd.package_lpa, pd.application_deadline,
               c.name as company_name, a.status, a.round_details, a.application_date
        FROM applications a
        JOIN students s ON a.student_id = s.id
        JOIN users u ON s.user_id = u.id
        JOIN placement_drives pd ON a.drive_id = pd.id
        JOIN companies c ON pd.company_id = c.id
    """
    if status_filter != "all":
        cursor.execute(query + " WHERE a.status = ? ORDER BY a.application_date DESC", (status_filter,))
    else:
        cursor.execute(query + " ORDER BY a.application_date DESC")

    apps = cursor.fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["App ID", "Student Name", "Roll Number", "Department", "CGPA", "Phone",
                     "Student Email", "Job Title", "Package (LPA)", "Deadline",
                     "Company", "Status", "Round Details", "Applied On"])
    for app in apps:
        writer.writerow([
            app["id"], app["student_name"], app["roll_number"], app["department"],
            app["cgpa"], app["phone"], app["student_email"], app["job_title"],
            app["package_lpa"], app["application_deadline"], app["company_name"],
            app["status"].replace("_", " ").title(), app["round_details"] or "",
            app["application_date"][:10] if app["application_date"] else ""
        ])
    output.seek(0)
    return Response(output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment;filename=applications_{status_filter}.csv"})
