from datetime import timedelta
from os import environ


def session_config() -> dict:
    return {
        "SECRET_KEY": environ.get("CAREER_PORTAL_SECRET_KEY"),
        "SESSION_COOKIE_SECURE": environ.get("CAREER_PORTAL_SECURE_COOKIES") == "1",
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_REFRESH_EACH_REQUEST": False,
        "PERMANENT_SESSION_LIFETIME": timedelta(hours=2),
    }
