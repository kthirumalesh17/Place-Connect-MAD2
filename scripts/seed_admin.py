"""
Seed script to create the default admin user.
Run this independently if needed: python scripts/seed_admin.py
Note: The app automatically seeds the admin on startup, so this is optional.
"""
import os
import sys
import sqlite3

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from werkzeug.security import generate_password_hash
from config import Config


def seed_admin():
    conn = sqlite3.connect(Config.DATABASE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Check if admin already exists
    cursor.execute("SELECT id FROM users WHERE email = ?", ("22f3002981@ds.study.iitm.ac.in",))
    if cursor.fetchone():
        print("Admin user already exists.")
        conn.close()
        return

    password_hash = generate_password_hash("Korra@123")
    cursor.execute(
        "INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)",
        ("22f3002981@ds.study.iitm.ac.in", password_hash, "admin"),
    )
    conn.commit()
    conn.close()
    print("Admin user created successfully!")
    print("  Email: 22f3002981@ds.study.iitm.ac.in")
    print("  Password: Korra@123")


if __name__ == "__main__":
    seed_admin()
