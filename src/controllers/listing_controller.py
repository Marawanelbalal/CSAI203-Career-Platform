from flask import Blueprint, current_app, flash, redirect, request, url_for
from flask.views import MethodView

from src.controllers.base_controller import BaseController
from src.models import company, listing as listing_model, screening_question

listing = Blueprint("listing", __name__)


class CompanyController(BaseController, MethodView):
    def current_recruiter(self):
        user = self.requireRole("Recruiter")
        if user["approval"] == "Rejected":
            self.deny()
        return user

    def get(self):
        user = self.current_recruiter()
        values = company.get_company(current_app.extensions["database"], user["id"])
        if values is None:
            self.deny()
        return self.render("listing/company.html", values=values, errors={}, sizes=company.COMPANY_SIZES)

    def post(self):
        user = self.current_recruiter()
        self.requireCsrf()
        values = {field: request.form.get(field, "") for field in company.COMPANY_FIELDS}
        errors = company.update_company(current_app.extensions["database"], user["id"], values)
        if errors is None:
            self.deny()
        if errors:
            return self.render(
                "listing/company.html", values=values, errors=errors, sizes=company.COMPANY_SIZES
            ), 422

        flash("Company profile saved.")
        return redirect(url_for("listing.company"), code=303)


class PublishListingController(BaseController, MethodView):
    def form(self, values, questions, errors):
        while len(questions) < screening_question.MAX_QUESTIONS:
            questions.append("")
        return self.render(
            "listing/listing_form.html",
            values=values,
            questions=questions[:screening_question.MAX_QUESTIONS],
            errors=errors,
            kinds=listing_model.KINDS,
            modes=listing_model.MODES,
            min_deadline=listing_model.cairo_now_input(),
        )

    def get(self):
        self.requireApprovedRecruiter()
        return self.form({"kind": "Internship", "mode": "On-site", "openings": "1"}, [], {})

    def post(self):
        user = self.requireApprovedRecruiter()
        self.requireCsrf()
        values = {field: request.form.get(field, "") for field in listing_model.LISTING_FIELDS}
        questions = request.form.getlist("questions")
        errors, listing_id = listing_model.publish_listing(
            current_app.extensions["database"], user["id"], values, questions
        )
        if errors is None:
            self.deny()
        if errors:
            return self.form(values, questions, errors), 422

        flash(f"Listing published. Students can now find “{values['title'].strip()}” in search.")
        return redirect(url_for("auth.dashboard"), code=303)


listing.add_url_rule("/company", view_func=CompanyController.as_view("company"))
listing.add_url_rule("/recruiter/listings/new", view_func=PublishListingController.as_view("publish"))