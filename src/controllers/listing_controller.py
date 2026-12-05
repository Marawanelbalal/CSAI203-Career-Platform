from flask import Blueprint, current_app, flash, redirect, request, url_for
from flask.views import MethodView

from src.controllers.base_controller import BaseController
from src.models import company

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


listing.add_url_rule("/company", view_func=CompanyController.as_view("company"))