import sqlite3
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
import re


def get_db(app):
    """Get a database connection with row factory enabled."""
    conn = sqlite3.connect(app.config["DATABASE"])
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(app):
    """Create all tables if they don't exist."""
    conn = get_db(app)
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin', 'company', 'student')),
            is_active INTEGER DEFAULT 1,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE,
            name TEXT NOT NULL,
            roll_number TEXT UNIQUE,
            department TEXT,
            cgpa REAL,
            phone TEXT,
            resume_path TEXT,
            year_of_passing INTEGER,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE,
            name TEXT NOT NULL,
            description TEXT,
            website TEXT,
            hr_name TEXT,
            hr_email TEXT,
            hr_phone TEXT,
            approval_status TEXT DEFAULT 'pending' CHECK(approval_status IN ('pending', 'approved', 'rejected')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS placement_drives (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            job_title TEXT NOT NULL,
            job_description TEXT,
            package_lpa REAL,
            eligibility_criteria TEXT,
            eligible_departments TEXT DEFAULT 'All',
            min_cgpa REAL DEFAULT 0.0,
            eligible_year TEXT DEFAULT 'All',
            application_deadline DATE,
            status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'approved', 'closed')),
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            drive_id INTEGER NOT NULL,
            application_date DATETIME DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'applied' CHECK(status IN ('applied', 'in_progress', 'shortlisted', 'selected', 'rejected')),
            round_details TEXT,
            interview_date TEXT,
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
            FOREIGN KEY (drive_id) REFERENCES placement_drives(id) ON DELETE CASCADE,
            UNIQUE(student_id, drive_id)
        );
    """)

    conn.commit()
    conn.close()


def seed_admin(app):
    """Create default admin user if not exists."""
    conn = get_db(app)
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM users WHERE email = ?", ("22f3002981@ds.study.iitm.ac.in",))
    if not cursor.fetchone():
        password_hash = generate_password_hash("Korra@123")
        cursor.execute(
            "INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)",
            ("22f3002981@ds.study.iitm.ac.in", password_hash, "admin"),
        )
        conn.commit()

    conn.close()


def check_student_eligibility(app, student_id, drive_id):
    """
    Check if a student is eligible for a placement drive.
    Returns: (is_eligible, eligibility_status_message)
    """
    conn = get_db(app)
    cursor = conn.cursor()
    
    try:
        # Get student details
        cursor.execute("""
            SELECT department, cgpa, year_of_passing 
            FROM students WHERE id = ?
        """, (student_id,))
        student = cursor.fetchone()
        
        if not student:
            return False, "Student not found"
        
        # Get drive eligibility criteria
        cursor.execute("""
            SELECT eligibility_criteria, application_deadline
            FROM placement_drives WHERE id = ?
        """, (drive_id,))
        drive = cursor.fetchone()
        
        if not drive:
            return False, "Drive not found"
        
        # Check if deadline has passed
        from datetime import datetime
        deadline = datetime.strptime(drive['application_deadline'], '%Y-%m-%d').date()
        if datetime.now().date() > deadline:
            return False, "Application deadline has passed"
        
        # Parse eligibility criteria (free text format like "CSE, ECE with CGPA >= 7.0")
        criteria_text = drive['eligibility_criteria'].lower() if drive['eligibility_criteria'] else ""
        
        # Check CGPA
        if student['cgpa']:
            cgpa_match = re.search(r'cgpa[:\s]*([>=<]+)\s*([\d.]+)', criteria_text)
            if cgpa_match:
                operator, required_cgpa = cgpa_match.groups()
                required_cgpa = float(required_cgpa)
                
                if operator == '>=' and student['cgpa'] < required_cgpa:
                    return False, f"Minimum CGPA requirement: {required_cgpa}, your CGPA: {student['cgpa']}"
                elif operator == '>' and student['cgpa'] <= required_cgpa:
                    return False, f"CGPA must be greater than {required_cgpa}, your CGPA: {student['cgpa']}"
                elif operator == '<=' and student['cgpa'] > required_cgpa:
                    return False, f"Maximum CGPA limit: {required_cgpa}, your CGPA: {student['cgpa']}"
        
        # Check department
        if student['department']:
            # Extract departments from criteria (e.g., "cse, ece, mech")
            dept_match = re.search(r'departments?[:\s]*([\w\s,]+?)(?:\s+with|\s+and|\s*$)', criteria_text)
            if dept_match:
                allowed_depts = [d.strip() for d in dept_match.group(1).split(',')]
                if student['department'].lower() not in [d.lower() for d in allowed_depts]:
                    return False, f"Department {student['department']} is not eligible. Eligible: {', '.join(allowed_depts)}"
        
        # Check year of passing
        if student['year_of_passing']:
            year_match = re.search(r'(?:year|batch|graduating|graduating class)[:\s]*(\d{4})', criteria_text)
            if year_match:
                required_year = int(year_match.group(1))
                if student['year_of_passing'] != required_year:
                    return False, f"Only batch {required_year} is eligible, your batch: {student['year_of_passing']}"
        
        conn.close()
        return True, "Student is eligible"
    
    except Exception as e:
        conn.close()
        return False, f"Error checking eligibility: {str(e)}"


class User(UserMixin):
    """User class for flask_login integration."""

    def __init__(self, id, email, password_hash, role, is_active, created_at=None):
        self.id = id
        self.email = email
        self.password_hash = password_hash
        self.role = role
        self._is_active = is_active
        self.created_at = created_at

    @property
    def is_active(self):
        return bool(self._is_active)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @staticmethod
    def get_by_id(app, user_id):
        conn = get_db(app)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return User(
                id=row["id"],
                email=row["email"],
                password_hash=row["password_hash"],
                role=row["role"],
                is_active=row["is_active"],
                created_at=row["created_at"],
            )
        return None

    @staticmethod
    def get_by_email(app, email):
        conn = get_db(app)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return User(
                id=row["id"],
                email=row["email"],
                password_hash=row["password_hash"],
                role=row["role"],
                is_active=row["is_active"],
                created_at=row["created_at"],
            )
        return None
