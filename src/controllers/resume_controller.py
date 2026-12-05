"""Class-based routes for a student's resume library (FR-04)."""

from flask import Blueprint, flash, redirect, request, session, url_for
from flask.views import MethodView

from src.controllers.base_controller import BaseController
from src.models.resume import Resume, ResumeError

bp = Blueprint("resumes", __name__)


class ResumeController(BaseController, MethodView):
    def get(self):
        self.requireRole(["Student"])
        return self.render("profile/resumes.html", {
            "resumes": Resume.list_for_student(int(session["user_id"])),
            "limit": 5,
        })

    def post(self):
        self.requireRole(["Student"])
        student_id = int(session["user_id"])
        action = request.form.get("action", "upload")
        try:
            if action == "upload":
                file = request.files.get("resume")
                if file is None or not file.filename:
                    raise ResumeError("Choose a resume file to upload.")
                Resume.upload(student_id, file, file.filename)
                flash("Resume uploaded.", "success")
            elif action == "default":
                Resume.set_default(student_id, int(request.form["resume_id"]))
                flash("Default resume updated.", "success")
            elif action == "delete":
                Resume.delete(student_id, int(request.form["resume_id"]))
                flash("Resume deleted.", "success")
            else:
                raise ResumeError("Unknown resume action.")
        except (ResumeError, KeyError, ValueError) as exc:
            flash(str(exc), "error")
        return redirect(url_for("resumes.library"))


bp.add_url_rule("/profile/resumes", view_func=ResumeController.as_view("library"), methods=["GET", "POST"])
