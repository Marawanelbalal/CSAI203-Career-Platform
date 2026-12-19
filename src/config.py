from datetime import timedelta
from os import environ
from secrets import token_hex
from shutil import rmtree
from tempfile import mkdtemp
from weakref import finalize


def configure(app, overrides: dict) -> None:
    mode = overrides.get("ENVIRONMENT", environ.get("CAREER_PORTAL_ENV", "development")).lower()
    if overrides.get("TESTING"):
        mode = "testing"
    if mode not in {"development", "testing", "production"}:
        raise ValueError(f"Unknown portal environment: {mode}")
    app.config.from_mapping(session_config(), DATABASE_PATH=environ.get("CAREER_PORTAL_DATABASE"))
    if mode == "testing":
        app.instance_path = mkdtemp(prefix="career-portal-")
        finalize(app, rmtree, app.instance_path, ignore_errors=True)
        app.config.update(TESTING=True, DATABASE_PATH=None, SECRET_KEY=token_hex(32), SESSION_COOKIE_SECURE=False)
    app.config.update(overrides)
    app.config["ENVIRONMENT"] = mode
    if mode == "production":
        if not (app.secret_key or "").strip():
            raise RuntimeError("Production requires CAREER_PORTAL_SECRET_KEY.")
        app.config.update(DEBUG=False, SESSION_COOKIE_SECURE=True)


def session_config() -> dict:
    return {
        "SECRET_KEY": environ.get("CAREER_PORTAL_SECRET_KEY"),
        "SESSION_COOKIE_SECURE": environ.get("CAREER_PORTAL_SECURE_COOKIES") == "1",
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_REFRESH_EACH_REQUEST": False,
        "PERMANENT_SESSION_LIFETIME": timedelta(hours=2),
    }
