from flask import Blueprint, current_app, flash, redirect, request, url_for
from flask.views import MethodView

from src.controllers.base_controller import BaseController
from src.models import interview_slot

bp = Blueprint("interview_schedule", __name__, url_prefix="/recruiter")


class SlotFormMixin:
    def form(self, values, errors, *, title, application_id, slot_id=None):
        return self.render(
            "interview/schedule_form.html",
            values=values,
            errors=errors,
            modes=interview_slot.MODES,
            min_start=interview_slot.cairo_now_input(),
            title=title,
            application_id=application_id,
            slot_id=slot_id,
        )


class InterviewListController(BaseController, MethodView):
    def get(self):
        user = self.requireApprovedRecruiter()
        slots = interview_slot.upcoming_for_recruiter(current_app.extensions["database"], user["id"])
        return self.render("interview/interviews.html", slots=slots)


class ScheduleInterviewController(SlotFormMixin, BaseController, MethodView):
    def application(self, application_id):
        user = self.requireApprovedRecruiter()
        application = interview_slot.get_application(current_app.extensions["database"], user["id"], application_id)
        if application is None:
            self.deny()
        return user, application

    def get(self, application_id: int):
        _, application = self.application(application_id)
        values = {"duration": "30", "mode": "Online"}
        errors = {} if application["status"] == "Shortlisted" else {
            "form": "Only shortlisted applications can be scheduled for an interview."
        }
        return self.form(values, errors, title=application["title"], application_id=application_id)

    def post(self, application_id: int):
        user, application = self.application(application_id)
        self.requireCsrf()
        values = {field: request.form.get(field, "") for field in interview_slot.SLOT_FIELDS}
        errors, _ = interview_slot.schedule(current_app.extensions["database"], user["id"], application_id, values)
        if errors is None:
            self.deny()
        if errors:
            return self.form(values, errors, title=application["title"], application_id=application_id), 422
        flash("Interview scheduled. The student has been notified.")
        return redirect(url_for("interview_schedule.list"), code=303)


class RescheduleInterviewController(SlotFormMixin, BaseController, MethodView):
    def get(self, slot_id: int):
        user = self.requireApprovedRecruiter()
        slot = interview_slot.get_for_edit(current_app.extensions["database"], user["id"], slot_id)
        if slot is None:
            self.deny()
        return self.form(slot, {}, title=slot["title"], application_id=slot["application_id"], slot_id=slot_id)

    def post(self, slot_id: int):
        user = self.requireApprovedRecruiter()
        self.requireCsrf()
        database = current_app.extensions["database"]
        slot = interview_slot.get_for_edit(database, user["id"], slot_id)
        if slot is None:
            self.deny()
        values = {field: request.form.get(field, "") for field in interview_slot.SLOT_FIELDS}
        errors = interview_slot.reschedule(database, user["id"], slot_id, values)
        if errors is None:
            self.deny()
        if errors:
            return self.form(values, errors, title=slot["title"], application_id=slot["application_id"], slot_id=slot_id), 422
        flash("Interview rescheduled. The student has been asked to respond again.")
        return redirect(url_for("interview_schedule.list"), code=303)


class CancelInterviewController(BaseController, MethodView):
    def post(self, slot_id: int):
        user = self.requireApprovedRecruiter()
        self.requireCsrf()
        if not interview_slot.cancel(current_app.extensions["database"], user["id"], slot_id):
            self.deny()
        flash("Interview canceled. The student has been notified.")
        return redirect(url_for("interview_schedule.list"), code=303)


bp.add_url_rule("/interviews", view_func=InterviewListController.as_view("list"))
bp.add_url_rule("/applications/<int:application_id>/interview", view_func=ScheduleInterviewController.as_view("schedule"))
bp.add_url_rule("/interviews/<int:slot_id>/edit", view_func=RescheduleInterviewController.as_view("reschedule"))
bp.add_url_rule("/interviews/<int:slot_id>/cancel", view_func=CancelInterviewController.as_view("cancel"))