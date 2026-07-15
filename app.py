import os
from flask import Flask, jsonify, send_from_directory
from flask_login import LoginManager, current_user
from config import Config
from models import init_db, seed_admin, User, get_db
from celery_tasks import celery_app
from apscheduler.schedulers.background import BackgroundScheduler
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_app():
    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.config.from_object(Config)
    # Accept JSON regardless of Content-Type header (needed for session-based SPA)
    app.config["PROPAGATE_EXCEPTIONS"] = True

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Initialize database
    init_db(app)
    seed_admin(app)

    # Celery context task
    celery_app.conf.update(app.config)

    class ContextTask(celery_app.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)

    celery_app.Task = ContextTask

    # APScheduler
    scheduler = BackgroundScheduler(daemon=True, timezone=Config.SCHEDULER_TIMEZONE)

    def scheduled_daily_reminder():
        try:
            from celery_tasks import send_daily_reminder
            send_daily_reminder.delay()
            logger.info("Daily reminder triggered")
        except Exception as e:
            logger.error(f"Error triggering daily reminder: {e}")

    def scheduled_monthly_report():
        try:
            from celery_tasks import generate_monthly_report
            generate_monthly_report.delay()
            logger.info("Monthly report triggered")
        except Exception as e:
            logger.error(f"Error triggering monthly report: {e}")

    scheduler.add_job(scheduled_daily_reminder, "cron", hour=9, minute=0,
                      id="daily_reminder_job", name="Daily Reminder Job")
    scheduler.add_job(scheduled_monthly_report, "cron", day=1, hour=0, minute=0,
                      id="monthly_report_job", name="Monthly Report Job")
    scheduler.start()
    logger.info("APScheduler started")

    # Flask-Login
    login_manager = LoginManager()
    login_manager.init_app(app)

    @login_manager.unauthorized_handler
    def unauthorized():
        return jsonify({"error": "Authentication required.", "authenticated": False}), 401

    @login_manager.user_loader
    def load_user(user_id):
        return User.get_by_id(app, int(user_id))

    # Register blueprints
    from blueprints.auth import auth_bp
    from blueprints.admin import admin_bp
    from blueprints.company import company_bp
    from blueprints.student import student_bp
    from blueprints.api import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(company_bp, url_prefix="/company")
    app.register_blueprint(student_bp, url_prefix="/student")
    app.register_blueprint(api_bp, url_prefix="/api")

    # Serve resume uploads
    @app.route("/static/uploads/resumes/<path:filename>")
    def serve_resume(filename):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    # Error handlers — JSON responses
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Not found."}), 404

    @app.errorhandler(403)
    def forbidden(e):
        return jsonify({"error": "Forbidden."}), 403

    @app.errorhandler(500)
    def server_error(e):
        return jsonify({"error": "Internal server error."}), 500

    # Single entry point — serve the Vue SPA
    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def index(path):
        # API and static routes are handled above; everything else → Vue SPA
        from flask import render_template
        return render_template("index.html")

    return app


if __name__ == "__main__":
    app = create_app()
    # Port 5000 is reserved by AirPlay Receiver on macOS — use 5001
    app.run(debug=True, host="127.0.0.1", port=5001)
