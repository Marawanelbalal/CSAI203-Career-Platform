"""Recruiter status update route for owned listings (FR-16)."""

from flask import Blueprint, flash, redirect, request, session, url_for
from flask.views import MethodView

from src.controllers.base_controller import BaseController
from src.models.application import Application, ApplicationError

bp = Blueprint("application_review", __name__)


class StatusController(BaseController, MethodView):
    def post(self, application_id: int):
        self.requireRole(["Recruiter"])
        try:
            Application.change_status(
                int(session["user_id"]), application_id,
                request.form.get("status", ""), request.form.get("comment", ""),
            )
            flash("Application status updated.", "success")
        except (ApplicationError, ValueError) as exc:
            flash(str(exc), "error")
        return redirect(request.referrer or url_for("applications.list"))


bp.add_url_rule("/applications/<int:application_id>/status", view_func=StatusController.as_view("change_status"), methods=["POST"])
