"""Administrator platform statistics and CSV export routes (FR-20)."""

from flask import Blueprint, Response, current_app, request
from flask.views import MethodView

from src.controllers.base_controller import BaseController
from src.models.administrator import Administrator, StatisticsError, default_range

bp = Blueprint("reports", __name__, url_prefix="/admin/statistics")


class StatisticsController(BaseController, MethodView):
    def get(self):
        self.requireRole("Administrator")
        start = request.args.get("start", "", type=str)
        end = request.args.get("end", "", type=str)
        try:
            report = Administrator.report(current_app.extensions["database"], start, end)
        except StatisticsError as error:
            default_start, default_end = default_range()
            return self.render("report/statistics.html", {
                "report": None,
                "start": start or default_start,
                "end": end or default_end,
                "error": str(error),
            }), 422
        return self.render("report/statistics.html", {
            "report": report, "start": report.start, "end": report.end, "error": None,
        })


class StatisticsExportController(BaseController, MethodView):
    def get(self):
        self.requireRole("Administrator")
        try:
            report = Administrator.report(
                current_app.extensions["database"],
                request.args.get("start", "", type=str),
                request.args.get("end", "", type=str),
            )
        except StatisticsError as error:
            return Response(f"{error}\n", status=422, mimetype="text/plain")
        filename = f"platform-statistics-{report.start}-to-{report.end}.csv"
        return Response(report.as_csv(), mimetype="text/csv", headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        })


bp.add_url_rule("", view_func=StatisticsController.as_view("index"), methods=["GET"])
bp.add_url_rule("/export.csv", view_func=StatisticsExportController.as_view("export"), methods=["GET"])
