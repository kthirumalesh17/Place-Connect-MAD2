#!/usr/bin/env python3
"""
Database migration script to add structured eligibility fields to placement_drives table.
Run this once after updating the database schema.
"""

import sqlite3
import os
from config import Config

def migrate():
    """Add eligibility columns to placement_drives if they don't exist."""
    db_path = Config.DATABASE
    
    if not os.path.exists(db_path):
        print("Database not found. It will be created on first app run.")
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Check if columns already exist
        cursor.execute("PRAGMA table_info(placement_drives)")
        columns = {row[1] for row in cursor.fetchall()}
        
        if 'eligible_departments' not in columns:
            print("Adding eligible_departments column...")
            cursor.execute("""
                ALTER TABLE placement_drives 
                ADD COLUMN eligible_departments TEXT DEFAULT 'All'
            """)
        
        if 'min_cgpa' not in columns:
            print("Adding min_cgpa column...")
            cursor.execute("""
                ALTER TABLE placement_drives 
                ADD COLUMN min_cgpa REAL DEFAULT 0.0
            """)
        
        if 'eligible_year' not in columns:
            print("Adding eligible_year column...")
            cursor.execute("""
                ALTER TABLE placement_drives 
                ADD COLUMN eligible_year TEXT DEFAULT 'All'
            """)

        # Also migrate applications table
        cursor.execute("PRAGMA table_info(applications)")
        app_columns = {row[1] for row in cursor.fetchall()}
        if 'interview_date' not in app_columns:
            print("Adding interview_date column to applications...")
            cursor.execute("""
                ALTER TABLE applications
                ADD COLUMN interview_date TEXT
            """)

        conn.commit()
        print("Migration completed successfully!")
        
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("Columns already exist. No migration needed.")
        else:
            print(f"Migration error: {e}")
            conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    migrate()
