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


class ListingFormMixin:
    def form(self, values, questions, errors, listing_id=None):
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
            listing_id=listing_id,
        )


class PublishListingController(ListingFormMixin, BaseController, MethodView):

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
        return redirect(url_for("listing.mine"), code=303)


class MyListingsController(BaseController, MethodView):
    def get(self):
        user = self.requireApprovedRecruiter()
        listings = listing_model.list_for_recruiter(current_app.extensions["database"], user["id"])
        return self.render("listing/my_listings.html", listings=listings)


class EditListingController(ListingFormMixin, BaseController, MethodView):
    def get(self, listing_id: int):
        user = self.requireApprovedRecruiter()
        found = listing_model.get_for_edit(current_app.extensions["database"], user["id"], listing_id)
        if found is None:
            self.deny()
        values, questions = found
        return self.form(values, questions, {}, listing_id)

    def post(self, listing_id: int):
        user = self.requireApprovedRecruiter()
        self.requireCsrf()
        values = {field: request.form.get(field, "") for field in listing_model.LISTING_FIELDS}
        questions = request.form.getlist("questions")
        errors = listing_model.update_listing(
            current_app.extensions["database"], user["id"], listing_id, values, questions
        )
        if errors is None:
            self.deny()
        if errors:
            return self.form(values, questions, errors, listing_id), 422

        flash("Listing updated. Existing applications keep the answers that were submitted.")
        return redirect(url_for("listing.mine"), code=303)


class ListingStateController(BaseController, MethodView):
    def post(self, listing_id: int):
        user = self.requireApprovedRecruiter()
        self.requireCsrf()
        state = request.form.get("state", "")
        errors = listing_model.change_state(current_app.extensions["database"], user["id"], listing_id, state)
        if errors is None:
            self.deny()
        if errors:
            flash(errors["state"], "error")
        elif state == "Closed":
            flash("Listing closed. Students can no longer apply, and existing applications are kept.")
        else:
            flash("Listing reopened. Students can apply again.")
        return redirect(url_for("listing.mine"), code=303)


class DeleteListingController(BaseController, MethodView):
    def post(self, listing_id: int):
        user = self.requireApprovedRecruiter()
        self.requireCsrf()
        errors = listing_model.delete_listing(current_app.extensions["database"], user["id"], listing_id)
        if errors is None:
            self.deny()
        if errors:
            flash(errors["delete"], "error")
        else:
            flash("Listing deleted.")
        return redirect(url_for("listing.mine"), code=303)


listing.add_url_rule("/company", view_func=CompanyController.as_view("company"))
listing.add_url_rule("/recruiter/listings/new", view_func=PublishListingController.as_view("publish"))
listing.add_url_rule("/recruiter/listings", view_func=MyListingsController.as_view("mine"))
listing.add_url_rule("/recruiter/listings/<int:listing_id>/edit", view_func=EditListingController.as_view("edit"))
listing.add_url_rule("/recruiter/listings/<int:listing_id>/state", view_func=ListingStateController.as_view("state"))
listing.add_url_rule("/recruiter/listings/<int:listing_id>/delete", view_func=DeleteListingController.as_view("delete"))