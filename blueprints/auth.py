from flask import Blueprint, jsonify, request, current_app, session
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash
from models import User, get_db

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/api/auth/login", methods=["POST"])
def login():
    if current_user.is_authenticated:
        return jsonify({"role": current_user.role, "email": current_user.email}), 200

    data = request.get_json(force=True, silent=True) or {}
    email = data.get("email", "").strip()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    user = User.get_by_email(current_app, email)

    if user and user.check_password(password):
        if not user.is_active:
            return jsonify({"error": "Your account has been deactivated. Contact the administrator."}), 403

        if user.role == "company":
            conn = get_db(current_app)
            cursor = conn.cursor()
            cursor.execute("SELECT approval_status FROM companies WHERE user_id = ?", (user.id,))
            company = cursor.fetchone()
            conn.close()
            if company and company["approval_status"] != "approved":
                return jsonify({"error": "Your company registration is pending admin approval."}), 403

        login_user(user)
        return jsonify({
            "message": "Login successful.",
            "role": user.role,
            "email": user.email,
            "id": user.id
        }), 200
    else:
        return jsonify({"error": "Invalid email or password."}), 401


@auth_bp.route("/api/auth/register/student", methods=["POST"])
def register_student():
    if current_user.is_authenticated:
        return jsonify({"error": "Already logged in."}), 400

    data = request.get_json(force=True, silent=True) or {}
    required = ["email", "password", "name", "roll_number", "department", "cgpa", "phone", "year_of_passing"]
    for field in required:
        if not data.get(field):
            return jsonify({"error": f"{field} is required."}), 400

    existing = User.get_by_email(current_app, data["email"])
    if existing:
        return jsonify({"error": "An account with this email already exists."}), 409

    conn = get_db(current_app)
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id FROM students WHERE roll_number = ?", (data["roll_number"],))
        if cursor.fetchone():
            conn.close()
            return jsonify({"error": "A student with this roll number already exists."}), 409

        try:
            cgpa = float(data["cgpa"])
            year = int(data["year_of_passing"])
        except (ValueError, TypeError):
            conn.close()
            return jsonify({"error": "Invalid CGPA or year of passing."}), 400

        password_hash = generate_password_hash(data["password"])
        cursor.execute(
            "INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)",
            (data["email"], password_hash, "student"),
        )
        user_id = cursor.lastrowid
        cursor.execute(
            """INSERT INTO students (user_id, name, roll_number, department, cgpa, phone, year_of_passing)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, data["name"], data["roll_number"], data["department"],
             cgpa, data["phone"], year),
        )
        conn.commit()
        return jsonify({"message": "Registration successful! You can now log in."}), 201
    except Exception as e:
        conn.rollback()
        return jsonify({"error": "Registration failed. Please try again."}), 500
    finally:
        conn.close()


@auth_bp.route("/api/auth/register/company", methods=["POST"])
def register_company():
    if current_user.is_authenticated:
        return jsonify({"error": "Already logged in."}), 400

    data = request.get_json(force=True, silent=True) or {}
    required = ["email", "password", "name", "hr_name", "hr_email", "hr_phone"]
    for field in required:
        if not data.get(field):
            return jsonify({"error": f"{field} is required."}), 400

    existing = User.get_by_email(current_app, data["email"])
    if existing:
        return jsonify({"error": "An account with this email already exists."}), 409

    conn = get_db(current_app)
    cursor = conn.cursor()
    try:
        password_hash = generate_password_hash(data["password"])
        cursor.execute(
            "INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)",
            (data["email"], password_hash, "company"),
        )
        user_id = cursor.lastrowid
        cursor.execute(
            """INSERT INTO companies (user_id, name, description, website, hr_name, hr_email, hr_phone)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, data["name"], data.get("description", ""), data.get("website", ""),
             data["hr_name"], data["hr_email"], data["hr_phone"]),
        )
        conn.commit()
        return jsonify({"message": "Company registration submitted! Please wait for admin approval before logging in."}), 201
    except Exception as e:
        conn.rollback()
        return jsonify({"error": "Registration failed. Please try again."}), 500
    finally:
        conn.close()


@auth_bp.route("/api/auth/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return jsonify({"message": "Logged out successfully."}), 200


@auth_bp.route("/api/auth/me", methods=["GET"])
def me():
    if current_user.is_authenticated:
        return jsonify({
            "authenticated": True,
            "id": current_user.id,
            "email": current_user.email,
            "role": current_user.role,
        }), 200
    return jsonify({"authenticated": False}), 200
