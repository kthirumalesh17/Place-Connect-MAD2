import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "placement-portal-secret-key-change-in-production")
    DATABASE = os.path.join(BASE_DIR, "placement_portal.db")
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads", "resumes")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB max upload
    ALLOWED_EXTENSIONS = {"pdf", "doc", "docx"}

    # Disable Flask-WTF CSRF globally — API uses session auth (same-origin fetch)
    WTF_CSRF_ENABLED = False
    
    # Redis Configuration
    REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
    CACHE_REDIS_URL = os.environ.get("CACHE_REDIS_URL", "redis://localhost:6379/1")
    
    # Celery Configuration
    CELERY_BROKER_URL = os.environ.get("CELERY_BROKER_URL", "redis://localhost:6379/0")
    CELERY_RESULT_BACKEND = os.environ.get("CELERY_RESULT_BACKEND", "redis://localhost:6379/0")
    
    # Email Configuration
    MAIL_SERVER = os.environ.get("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", 587))
    MAIL_USE_TLS = os.environ.get("MAIL_USE_TLS", True)
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME", "your-email@gmail.com")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD", "your-app-password")
    MAIL_DEFAULT_SENDER = os.environ.get("MAIL_DEFAULT_SENDER", "placement-portal@iitm.ac.in")
    
    # Google Chat Webhook (optional — for notifications)
    GOOGLE_CHAT_WEBHOOK = os.environ.get("GOOGLE_CHAT_WEBHOOK", "")

    # Job Scheduling
    SCHEDULER_TIMEZONE = "Asia/Kolkata"
    DAILY_REMINDER_TIME = "09:00"  # 9 AM IST
    MONTHLY_REPORT_DAY = 1  # First day of month
    MONTHLY_REPORT_TIME = "00:00"  # Midnight IST
