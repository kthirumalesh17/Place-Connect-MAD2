from celery import Celery
from config import Config
import smtplib
import sys
import os

# Ensure the project root is on the path so 'app' can be imported by workers
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import csv
import io
import json
import urllib.request
import urllib.error
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

celery_app = Celery(__name__)
celery_app.conf.broker_url = Config.CELERY_BROKER_URL
celery_app.conf.result_backend = Config.CELERY_RESULT_BACKEND
celery_app.conf.broker_connection_retry_on_startup = True
celery_app.conf.timezone = "UTC"
celery_app.conf.task_serializer = "json"
celery_app.conf.accept_content = ["json"]
celery_app.conf.result_serializer = "json"


# ---------------------------------------------------------------------------
# Email helpers
# ---------------------------------------------------------------------------

def send_smtp_email(recipient, subject, html_content, attachment_csv=None, attachment_filename=None):
    """Send email via SMTP. Optionally attach a CSV string."""
    try:
        msg = MIMEMultipart("mixed")
        msg["Subject"] = subject
        msg["From"] = Config.MAIL_DEFAULT_SENDER
        msg["To"] = recipient

        alt_part = MIMEMultipart("alternative")
        alt_part.attach(MIMEText(html_content, "html"))
        msg.attach(alt_part)

        if attachment_csv and attachment_filename:
            part = MIMEBase("text", "csv")
            part.set_payload(attachment_csv.encode("utf-8"))
            encoders.encode_base64(part)
            part.add_header("Content-Disposition", "attachment",
                            filename=attachment_filename)
            msg.attach(part)

        with smtplib.SMTP(Config.MAIL_SERVER, Config.MAIL_PORT) as server:
            if Config.MAIL_USE_TLS:
                server.starttls()
            server.login(Config.MAIL_USERNAME, Config.MAIL_PASSWORD)
            server.send_message(msg)

        logger.info(f"Email sent to {recipient}: {subject}")
        return True
    except Exception as e:
        logger.error(f"Failed to send email to {recipient}: {e}")
        return False


# ---------------------------------------------------------------------------
# Google Chat Webhook helper
# ---------------------------------------------------------------------------

def send_gchat_message(webhook_url, text):
    """Send a plain-text message to a Google Chat space via webhook."""
    if not webhook_url:
        logger.warning("GOOGLE_CHAT_WEBHOOK not configured – skipping G-Chat notification.")
        return False
    try:
        payload = json.dumps({"text": text}).encode("utf-8")
        req = urllib.request.Request(
            webhook_url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            logger.info(f"G-Chat notification sent. Status: {resp.status}")
            return True
    except urllib.error.URLError as e:
        logger.error(f"Failed to send G-Chat message: {e}")
        return False


# ---------------------------------------------------------------------------
# Task: Daily reminders
# ---------------------------------------------------------------------------

@celery_app.task(name="send_daily_reminder", bind=True)
def send_daily_reminder(self):
    """
    Send daily reminders to students about upcoming deadlines.
    Notifications are sent via:
      1. Email (SMTP)
      2. Google Chat webhook (if configured)
    """
    try:
        from app import create_app
        from models import get_db

        app = create_app()
        with app.app_context():
            conn = get_db(app)
            cursor = conn.cursor()

            cursor.execute("""
                SELECT DISTINCT s.id, u.email, s.name,
                       pd.application_deadline, pd.job_title, c.name as company_name
                FROM students s
                JOIN users u ON s.user_id = u.id
                JOIN applications a ON s.id = a.student_id
                JOIN placement_drives pd ON a.drive_id = pd.id
                JOIN companies c ON pd.company_id = c.id
                WHERE date(pd.application_deadline) > date('now')
                  AND date(pd.application_deadline) <= date('now', '+3 days')
                  AND a.status = 'applied'
                  AND u.is_active = 1
            """)
            reminders = cursor.fetchall()
            conn.close()

            reminder_count = 0
            gchat_lines = []

            for reminder in reminders:
                subject = (
                    f"Reminder: Deadline for {reminder['company_name']} – {reminder['job_title']}"
                )
                html_content = f"""
                <html><body style="font-family:Arial,sans-serif;">
                  <h2>Application Deadline Reminder</h2>
                  <p>Hi {reminder['name']},</p>
                  <p>The application deadline for <strong>{reminder['job_title']}</strong>
                  at <strong>{reminder['company_name']}</strong> is
                  <strong>{reminder['application_deadline']}</strong>.</p>
                  <p>Log in to PlaceConnect to check your status.</p>
                  <p><strong>Placement Portal Team</strong></p>
                  <p style="color:#999;font-size:12px;">Automated email – do not reply.</p>
                </body></html>
                """
                if send_smtp_email(reminder["email"], subject, html_content):
                    reminder_count += 1

                gchat_lines.append(
                    f"• {reminder['name']} – {reminder['job_title']} @ {reminder['company_name']}"
                    f" (deadline: {reminder['application_deadline']})"
                )

            # G-Chat notification — one consolidated message per run
            if gchat_lines and Config.GOOGLE_CHAT_WEBHOOK:
                gchat_text = (
                    f"*📅 PlaceConnect Daily Reminder* – {datetime.now().strftime('%Y-%m-%d')}\n"
                    f"{reminder_count} student(s) reminded about upcoming deadlines:\n"
                    + "\n".join(gchat_lines)
                )
                send_gchat_message(Config.GOOGLE_CHAT_WEBHOOK, gchat_text)

            logger.info(f"Daily reminders sent to {reminder_count} students")
            return f"Sent reminders to {reminder_count} students"
    except Exception as e:
        logger.error(f"Error in send_daily_reminder: {e}")
        return f"Error: {e}"


# ---------------------------------------------------------------------------
# Task: Monthly activity report
# ---------------------------------------------------------------------------

@celery_app.task(name="generate_monthly_report", bind=True)
def generate_monthly_report(self):
    """Generate and email monthly placement activity report to admin."""
    try:
        from app import create_app
        from models import get_db

        app = create_app()
        with app.app_context():
            conn = get_db(app)
            cursor = conn.cursor()

            cursor.execute("""
                SELECT
                    COUNT(DISTINCT pd.id) as drives_conducted,
                    COUNT(DISTINCT a.id) as total_applications,
                    COUNT(DISTINCT CASE WHEN a.status = 'selected' THEN a.id END) as students_selected,
                    COUNT(DISTINCT CASE WHEN a.status = 'shortlisted' THEN a.id END) as shortlisted,
                    COUNT(DISTINCT CASE WHEN a.status = 'rejected' THEN a.id END) as rejected
                FROM placement_drives pd
                LEFT JOIN applications a ON pd.id = a.drive_id
                WHERE strftime('%m', pd.created_at) = strftime('%m', 'now')
                  AND strftime('%Y', pd.created_at) = strftime('%Y', 'now')
            """)
            stats = cursor.fetchone()

            cursor.execute("""
                SELECT c.name, COUNT(a.id) as application_count
                FROM companies c
                LEFT JOIN placement_drives pd ON c.id = pd.company_id
                LEFT JOIN applications a ON pd.id = a.drive_id
                WHERE strftime('%m', pd.created_at) = strftime('%m', 'now')
                  AND strftime('%Y', pd.created_at) = strftime('%Y', 'now')
                GROUP BY c.id
                ORDER BY application_count DESC LIMIT 5
            """)
            top_companies = cursor.fetchall()

            cursor.execute("SELECT email FROM users WHERE role = 'admin' AND is_active = 1 LIMIT 1")
            admin = cursor.fetchone()
            conn.close()

            if not admin:
                logger.warning("No admin found for monthly report")
                return "No admin found"

            company_rows = "".join(
                f"<tr><td style='border:1px solid #ddd;padding:8px'>{c['name']}</td>"
                f"<td style='border:1px solid #ddd;padding:8px'>{c['application_count']}</td></tr>"
                for c in top_companies
            )

            report_html = f"""
            <html><body style="font-family:Arial,sans-serif;line-height:1.6;">
              <h1 style="color:#2563eb;">Monthly Placement Activity Report</h1>
              <p><strong>Period:</strong> {datetime.now().strftime('%B %Y')}</p>
              <p><strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>

              <h2>Summary</h2>
              <table style="border-collapse:collapse;width:100%;margin:20px 0">
                <tr style="background:#f2f2f2">
                  <th style="border:1px solid #ddd;padding:10px;text-align:left">Metric</th>
                  <th style="border:1px solid #ddd;padding:10px;text-align:right">Count</th>
                </tr>
                <tr><td style="border:1px solid #ddd;padding:10px">Drives Conducted</td>
                    <td style="border:1px solid #ddd;padding:10px;text-align:right"><strong>{stats['drives_conducted']}</strong></td></tr>
                <tr style="background:#f9f9f9"><td style="border:1px solid #ddd;padding:10px">Total Applications</td>
                    <td style="border:1px solid #ddd;padding:10px;text-align:right"><strong>{stats['total_applications']}</strong></td></tr>
                <tr><td style="border:1px solid #ddd;padding:10px">Students Selected</td>
                    <td style="border:1px solid #ddd;padding:10px;text-align:right"><strong style="color:green">{stats['students_selected']}</strong></td></tr>
                <tr style="background:#f9f9f9"><td style="border:1px solid #ddd;padding:10px">Shortlisted</td>
                    <td style="border:1px solid #ddd;padding:10px;text-align:right"><strong>{stats['shortlisted']}</strong></td></tr>
                <tr><td style="border:1px solid #ddd;padding:10px">Rejected</td>
                    <td style="border:1px solid #ddd;padding:10px;text-align:right"><strong style="color:red">{stats['rejected']}</strong></td></tr>
              </table>

              <h2>Top 5 Companies</h2>
              <table style="border-collapse:collapse;width:100%">
                <tr style="background:#f2f2f2">
                  <th style="border:1px solid #ddd;padding:10px;text-align:left">Company</th>
                  <th style="border:1px solid #ddd;padding:10px;text-align:right">Applications</th>
                </tr>
                {company_rows}
              </table>

              <br><hr>
              <p style="color:#999;font-size:12px;">Automated report – do not reply.</p>
            </body></html>
            """

            subject = f"Monthly Placement Report – {datetime.now().strftime('%B %Y')}"
            send_smtp_email(admin["email"], subject, report_html)

            # G-Chat notification for monthly report
            if Config.GOOGLE_CHAT_WEBHOOK:
                gchat_text = (
                    f"*📊 Monthly Placement Report* – {datetime.now().strftime('%B %Y')}\n"
                    f"Drives: {stats['drives_conducted']} | Applications: {stats['total_applications']}"
                    f" | Selected: {stats['students_selected']}\n"
                    f"Full report sent to admin email."
                )
                send_gchat_message(Config.GOOGLE_CHAT_WEBHOOK, gchat_text)

            logger.info("Monthly report sent")
            return "Monthly report generated and sent successfully"
    except Exception as e:
        logger.error(f"Error in generate_monthly_report: {e}")
        return f"Error: {e}"


# ---------------------------------------------------------------------------
# Task: Export student applications as CSV  (async, with email alert)
# ---------------------------------------------------------------------------

@celery_app.task(name="export_student_applications", bind=True)
def export_student_applications(self, student_id, student_email=None):
    """
    Export student's application history as CSV.
    Sends the CSV as an email attachment when done (alert on completion).
    Returns the CSV string so it can also be downloaded via the status page.
    """
    try:
        from app import create_app
        from models import get_db

        app = create_app()
        with app.app_context():
            conn = get_db(app)
            cursor = conn.cursor()

            cursor.execute("SELECT name, roll_number FROM students WHERE id = ?", (student_id,))
            student = cursor.fetchone()
            if not student:
                conn.close()
                return None

            cursor.execute("""
                SELECT
                    a.id,
                    s.roll_number,
                    s.name as student_name,
                    c.name as company_name,
                    pd.job_title,
                    pd.package_lpa,
                    a.status,
                    a.application_date,
                    pd.application_deadline
                FROM applications a
                JOIN students s ON a.student_id = s.id
                JOIN placement_drives pd ON a.drive_id = pd.id
                JOIN companies c ON pd.company_id = c.id
                WHERE s.id = ?
                ORDER BY a.application_date DESC
            """, (student_id,))
            applications = cursor.fetchall()
            conn.close()

            # Build CSV
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(["App ID", "Roll Number", "Student Name", "Company",
                             "Job Title", "Package (LPA)", "Status", "Applied Date", "Deadline"])
            for row in applications:
                writer.writerow([
                    row["id"], row["roll_number"], row["student_name"],
                    row["company_name"], row["job_title"],
                    row["package_lpa"] or "N/A", row["status"],
                    row["application_date"], row["application_deadline"]
                ])
            csv_content = output.getvalue()

            # ── Alert: email the CSV to the student ──────────────────────────
            if student_email:
                subject = "PlaceConnect – Your Application Export is Ready"
                html_body = f"""
                <html><body style="font-family:Arial,sans-serif;">
                  <h2>Your Export is Ready!</h2>
                  <p>Hi {student['name']},</p>
                  <p>Your placement application history has been exported successfully.</p>
                  <p>The CSV file is attached to this email.</p>
                  <br>
                  <p><strong>Placement Portal Team</strong></p>
                  <p style="color:#999;font-size:12px;">Automated email – do not reply.</p>
                </body></html>
                """
                filename = f"{student['roll_number']}_applications.csv"
                send_smtp_email(student_email, subject, html_body,
                                attachment_csv=csv_content,
                                attachment_filename=filename)

                # G-Chat alert (optional)
                if Config.GOOGLE_CHAT_WEBHOOK:
                    send_gchat_message(
                        Config.GOOGLE_CHAT_WEBHOOK,
                        f"✅ *Export Ready* – {student['name']} ({student['roll_number']}) "
                        f"has exported their application history ({len(applications)} records)."
                    )

            logger.info(f"CSV export done for student {student_id}")
            return csv_content

    except Exception as e:
        logger.error(f"Error in export_student_applications: {e}")
        return None
