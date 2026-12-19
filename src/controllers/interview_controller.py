"""Student interview invitation display and response routes (FR-10)."""

from flask import Blueprint, Response, abort, flash, redirect, request, session, url_for
from flask.views import MethodView

from src.controllers.base_controller import BaseController
from src.models.interview import Interview, InterviewError
from src.services.calendar_adapter import CalendarAdapter

bp = Blueprint("student_interviews", __name__)


class InterviewListController(BaseController, MethodView):
    def get(self):
        self.requireRole(["Student"])
        return self.render("interview/invitation.html", {
            "interviews": Interview.upcoming_for_student(int(session["user_id"]))
        })


class InterviewResponseController(BaseController, MethodView):
    def post(self, interview_id: int):
        self.requireRole(["Student"])
        try:
            Interview.respond(
                int(session["user_id"]), interview_id,
                request.form.get("response", ""), request.form.get("comment", ""),
            )
            flash("Your interview response was sent.", "success")
        except InterviewError as exc:
            flash(str(exc), "error")
        return redirect(url_for("student_interviews.list"))


class InterviewCalendarController(BaseController, MethodView):
    def get(self, interview_id: int):
        self.requireRole(["Student"])
        interviews = Interview.upcoming_for_student(int(session["user_id"]))
        interview = next((item for item in interviews if item["id"] == interview_id), None)
        if interview is None:
            abort(404)
        return Response(CalendarAdapter.export(interview), content_type="text/calendar; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="interview-{interview_id}.ics"'})


bp.add_url_rule("/interviews", view_func=InterviewListController.as_view("list"), methods=["GET"])
bp.add_url_rule("/interviews/<int:interview_id>/respond", view_func=InterviewResponseController.as_view("respond"), methods=["POST"])
bp.add_url_rule("/interviews/<int:interview_id>/calendar", view_func=InterviewCalendarController.as_view("calendar"), methods=["GET"])
