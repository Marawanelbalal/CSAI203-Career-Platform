"""Student application submission, withdrawal, and tracking routes."""

from flask import Blueprint, Response, current_app, flash, redirect, request, session, url_for
from flask.views import MethodView

from src.controllers.base_controller import BaseController
from src.models.application import Application, ApplicationError
from src.models.listing_search import ListingSearch
from src.models.resume import Resume
from src.models.status_history_entry import StatusHistoryEntry

bp = Blueprint("applications", __name__)


class ApplyController(BaseController, MethodView):
    def get(self, listing_id: int):
        self.requireRole(["Student"])
        listing = ListingSearch.get_open_listing(listing_id)
        if listing is None:
            from flask import abort
            abort(404)
        return self.render("application/apply.html", {
            "listing": listing,
            "resumes": Resume.list_for_student(int(session["user_id"])),
        })

    def post(self, listing_id: int):
        self.requireRole(["Student"])
        answers = request.form.getlist("answers")
        try:
            application_id = Application.submit(
                int(session["user_id"]), listing_id,
                int(request.form["resume_id"]), request.form.get("cover_note", ""), answers,
            )
            flash("Your application was submitted.", "success")
            return redirect(url_for("applications.history", application_id=application_id))
        except (ApplicationError, KeyError, ValueError) as exc:
            flash(str(exc), "error")
            return redirect(url_for("listing_search.detail", listing_id=listing_id))


class ApplicationListController(BaseController, MethodView):
    def get(self):
        self.requireRole(["Student"])
        return self.render("application/applications.html", {
            "applications": Application.for_student(int(session["user_id"]))
        })


class ApplicationHistoryController(BaseController, MethodView):
    def get(self, application_id: int):
        self.requireRole(["Student"])
        try:
            entries = Application.history(int(session["user_id"]), application_id)
        except ApplicationError:
            from flask import abort
            abort(404)
        return self.render("application/history.html", {
            "application_id": application_id, "history": entries,
        })


class HistoryExportController(BaseController, MethodView):
    def get(self):
        student = self.requireRole("Student")
        rows = StatusHistoryEntry.export_csv(current_app.extensions["database"], student["id"])
        return Response(rows, mimetype="text/csv", headers={
            "Content-Disposition": 'attachment; filename="application-history.csv"',
        })


class WithdrawalController(BaseController, MethodView):
    def post(self, application_id: int):
        self.requireRole(["Student"])
        try:
            Application.withdraw(int(session["user_id"]), application_id)
            flash("Application withdrawn.", "success")
        except ApplicationError as exc:
            flash(str(exc), "error")
        return redirect(url_for("applications.list"))


bp.add_url_rule("/listings/<int:listing_id>/apply", view_func=ApplyController.as_view("apply"), methods=["GET", "POST"])
bp.add_url_rule("/applications", view_func=ApplicationListController.as_view("list"), methods=["GET"])
bp.add_url_rule("/applications/history.csv", view_func=HistoryExportController.as_view("export"))
bp.add_url_rule("/applications/<int:application_id>/history", view_func=ApplicationHistoryController.as_view("history"), methods=["GET"])
bp.add_url_rule("/applications/<int:application_id>/withdraw", view_func=WithdrawalController.as_view("withdraw"), methods=["POST"])
