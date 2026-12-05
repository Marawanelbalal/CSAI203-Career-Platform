from flask import Blueprint, current_app, flash, redirect, request, url_for
from flask.views import MethodView

from src.controllers.base_controller import BaseController
from src.models import student

profile = Blueprint("profile", __name__)


class ProfileController(BaseController, MethodView):
    def get(self):
        user = self.requireRole("Student")
        values = student.get_profile(current_app.extensions["database"], user["id"])
        if values is None:
            self.deny()
        return self.render("profile/profile.html", values=values, errors={})

    def post(self):
        user = self.requireRole("Student")
        self.requireCsrf()
        values = {field: request.form.get(field, "") for field in student.PROFILE_FIELDS}
        errors = student.update_profile(current_app.extensions["database"], user["id"], values)
        if errors is None:
            self.deny()
        if errors:
            return self.render("profile/profile.html", values=values, errors=errors), 422

        flash("Profile saved.")
        return redirect(url_for("profile.edit"), code=303)


profile.add_url_rule("/profile", view_func=ProfileController.as_view("edit"))
