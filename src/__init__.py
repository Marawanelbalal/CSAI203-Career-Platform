from pathlib import Path

import click
from dotenv import load_dotenv
from flask import Flask, g, request

from src.config import configure
from src.controllers.applicant_controller import bp as applicants
from src.controllers.approval_controller import approval  
from src.controllers.auth_controller import auth
from src.controllers.base_controller import csrf_token, load_session
from src.controllers.interview_schedule_controller import bp as interview_schedule
from src.controllers.listing_report_controller import bp as listing_reports
from src.controllers.moderation_controller import bp as moderation
from src.controllers.notification_controller import bp as notifications
from src.controllers.password_controller import bp as password
from src.controllers.profile_controller import profile
from src.controllers.report_controller import bp as reports
from src.controllers.listing_controller import listing  
from src.controllers.rabie_routes import register_rabie_blueprints
from src.controllers.saved_controller import bp as saved
from src.models.notification import Notification
from src.repositories.database import Database, close_request_connection


def create_app(config: dict | None = None) -> Flask:
    load_dotenv(Path(__file__).resolve().parents[1] / ".env", override=False)
    app = Flask(__name__)
    configure(app, config or {})
    if not app.config["DATABASE_PATH"]:
        app.config["DATABASE_PATH"] = Path(app.instance_path) / "career_portal.db"
    database = Database(app.config["DATABASE_PATH"])
    if app.config["ENVIRONMENT"] == "development" and not app.secret_key:
        key_path = Path(app.instance_path) / "development.key"
        if key_path.is_file():
            app.secret_key = key_path.read_text(encoding="ascii").strip()
    app.extensions["database"] = database
    app.teardown_request(close_request_connection)
    app.register_blueprint(auth)
    app.register_blueprint(profile)
    app.register_blueprint(listing) 
    app.register_blueprint(approval)     
    app.register_blueprint(saved)
    app.register_blueprint(notifications)
    app.register_blueprint(reports)
    app.register_blueprint(listing_reports)
    app.register_blueprint(moderation)
    app.register_blueprint(applicants)
    app.register_blueprint(interview_schedule)
    app.register_blueprint(password)
    app.before_request(load_session)
    register_rabie_blueprints(app)
    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.context_processor
    def inject_unread_notifications() -> dict[str, int]:
        user = getattr(g, "user", None)
        if user is None:
            return {"unread_notifications": 0}
        return {"unread_notifications": Notification.unread_count(user["id"])}

    @app.after_request
    def prevent_page_caching(response):
        if request.endpoint not in ("static", "health"):
            response.cache_control.no_store = True
        return response

    @app.cli.command("init-db")
    def init_db() -> None:
        database.initialize()
        click.echo(f"Database initialized: {database.path}")

    @app.get("/healthz")
    def health() -> str:
        return "ok\n"

    return app
