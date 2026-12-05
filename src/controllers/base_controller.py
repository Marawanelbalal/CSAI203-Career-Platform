from hmac import compare_digest
from secrets import token_urlsafe
from time import time

from flask import abort, current_app, g, render_template, request, session

from src.models import user_account


def load_session() -> None:
    g.user = None
    if request.endpoint in ("static", "health") or "account_id" not in session:
        return
    if time() >= session.get("expires_at", 0):
        session.clear()
        return
    user = user_account.session_user(current_app.extensions["database"], session["account_id"])
    if user is None or user["state"] != "Active" or user["session_version"] != session.get("session_version"):
        session.clear()
        return
    g.user = user
    if session.get("user_id") != user["id"]:
        session["user_id"] = user["id"]


def start_session(account_id: int, version: int) -> None:
    session.clear()
    session.permanent = True
    session["account_id"] = account_id
    session["session_version"] = version
    session["expires_at"] = time() + current_app.permanent_session_lifetime.total_seconds()


def csrf_token() -> str:
    if not current_app.secret_key:
        abort(503, "Set CAREER_PORTAL_SECRET_KEY before using account forms.")
    if "csrf_token" not in session:
        session["csrf_token"] = token_urlsafe(32)
    return session["csrf_token"]


class BaseController:
    @staticmethod
    def requireLogin():
        if g.user is None:
            BaseController.deny()
        return g.user

    @staticmethod
    def requireRole(*roles: str | list[str] | tuple[str, ...]):
        user = BaseController.requireLogin()
        allowed = roles[0] if len(roles) == 1 and isinstance(roles[0], (list, tuple)) else roles
        if user["role"] not in allowed:
            BaseController.deny()
        return user

    @staticmethod
    def requireOwner(owner_id: int):
        user = BaseController.requireLogin()
        if user["id"] != owner_id:
            BaseController.deny()
        return user

    @staticmethod
    def requireApprovedRecruiter():
        user = BaseController.requireRole("Recruiter")
        if user["approval"] != "Approved":
            BaseController.deny()
        return user

    @staticmethod
    def requireCsrf() -> None:
        expected = session.get("csrf_token", "")
        received = request.form.get("csrf_token", "")
        if not expected or not compare_digest(expected.encode(), received.encode()):
            abort(400, "The form expired. Reload the page and try again.")

    @staticmethod
    def deny() -> None:
        account_id = g.user["id"] if g.user else None
        current_app.logger.warning("Access denied: account=%s endpoint=%s", account_id, request.endpoint)
        abort(403)

    @staticmethod
    def render(template: str, context: dict | None = None, **values):
        return render_template(template, **((context or {}) | values))
