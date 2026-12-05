from flask import Blueprint, current_app, flash, redirect, request, url_for
from flask.views import MethodView

from src.controllers.base_controller import BaseController
from src.models import recruiter

approval = Blueprint("approval", __name__, url_prefix="/admin/recruiters")


class PendingRecruitersController(BaseController, MethodView):
    def get(self):
        self.requireRole("Administrator")
        pending = recruiter.list_pending(current_app.extensions["database"])
        return self.render("approval/pending.html", recruiters=pending)


class RecruiterReviewController(BaseController, MethodView):
    def get(self, recruiter_id: int):
        self.requireRole("Administrator")
        details = recruiter.get_pending(current_app.extensions["database"], recruiter_id)
        if details is None:
            flash("This recruiter is no longer pending review.", "error")
            return redirect(url_for("approval.pending"), code=303)
        return self.render("approval/recruiter_review.html", recruiter=details, reason="", errors={})

    def post(self, recruiter_id: int):
        admin = self.requireRole("Administrator")
        self.requireCsrf()
        database = current_app.extensions["database"]
        decision = request.form.get("decision", "")
        reason = request.form.get("reason", "")
        errors = recruiter.decide(database, admin["id"], recruiter_id, decision, reason)
        if errors is None:
            flash("This recruiter was already reviewed, so no change was made.", "error")
            return redirect(url_for("approval.pending"), code=303)
        if errors:
            details = recruiter.get_pending(database, recruiter_id)
            if details is None:
                return redirect(url_for("approval.pending"), code=303)
            return self.render(
                "approval/recruiter_review.html", recruiter=details, reason=reason, errors=errors
            ), 422

        flash("Recruiter approved. They can now publish listings." if decision == "Approved"
              else "Recruiter rejected. They will see your reason on their dashboard.")
        return redirect(url_for("approval.pending"), code=303)


approval.add_url_rule("", view_func=PendingRecruitersController.as_view("pending"))
approval.add_url_rule("/<int:recruiter_id>", view_func=RecruiterReviewController.as_view("review"))