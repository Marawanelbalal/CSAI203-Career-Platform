from flask import Blueprint, current_app, flash, redirect, request, session, url_for
from flask.views import MethodView

from src.controllers.base_controller import BaseController
from src.models import password_change

bp = Blueprint("password", __name__)


class ChangePasswordController(BaseController, MethodView):
    def get(self):
        self.requireLogin()
        return self.render("account/change_password.html", errors={})

    def post(self):
        user = self.requireLogin()
        self.requireCsrf()
        errors = password_change.change_password(
            current_app.extensions["database"], user["id"],
            request.form.get("old_password", ""), request.form.get("new_password", ""),
        )
        if errors is None:
            self.deny()
        if errors:
            return self.render("account/change_password.html", errors=errors), 422

        session.clear()
        flash("Password changed. Log in with your new password.")
        return redirect(url_for("auth.login"), code=303)


bp.add_url_rule("/account/password", view_func=ChangePasswordController.as_view("change"))