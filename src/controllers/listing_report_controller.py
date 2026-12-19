from flask import Blueprint, flash, redirect, request, url_for
from flask.views import MethodView

from src.controllers.base_controller import BaseController
from src.models.listing_report import ListingReport

bp = Blueprint("listing_reports", __name__)


class ReportListingController(BaseController, MethodView):
    def post(self, listing_id):
        student = self.requireRole("Student")
        self.requireCsrf()
        try:
            receipt = ListingReport.submit(student["id"], listing_id, request.form.get("reason", ""))
        except ValueError as error:
            flash(str(error), "error")
        else:
            if receipt is None:
                flash("This listing is no longer open for reports.", "error")
                return redirect(url_for("listing_search.search"), code=303)
            flash(f"Report #{receipt} is waiting for administrator review.", "success")
        return redirect(url_for("listing_search.detail", listing_id=listing_id), code=303)


class ReportQueueController(BaseController, MethodView):
    def get(self):
        self.requireRole("Administrator")
        return self.render("report/queue.html", reports=ListingReport.pending())

    def post(self, report_id):
        admin = self.requireRole("Administrator")
        self.requireCsrf()
        if ListingReport.review(report_id, admin["id"]):
            flash("Report marked as reviewed.", "success")
        else:
            flash("This report is no longer pending.", "error")
        return redirect(url_for("listing_reports.queue"), code=303)


bp.add_url_rule("/listings/<int:listing_id>/report", view_func=ReportListingController.as_view("submit"))
bp.add_url_rule("/admin/reports", view_func=ReportQueueController.as_view("queue"), methods=["GET"])
bp.add_url_rule("/admin/reports/<int:report_id>/review", view_func=ReportQueueController.as_view("review"), methods=["POST"])
