from flask import Blueprint, current_app, g, redirect, request, session, url_for
from flask.views import MethodView

from src.controllers.base_controller import BaseController, start_session
from src.models import user_account

auth = Blueprint("auth", __name__)


class RegistrationController(BaseController, MethodView):
    def get(self):
        return self.render("auth/register.html", values={}, errors={})

    def post(self):
        self.requireCsrf()
        values = {field: request.form.get(field, "") for field in ("email", "full_name", "role", "company_name")}
        try:
            account_id = user_account.register(
                current_app.extensions["database"], password=request.form.get("password", ""), **values
            )
        except user_account.RegistrationError as error:
            return self.render("auth/register.html", values=values, errors={error.field: str(error)}), 422

        start_session(account_id, 0)
        return redirect(url_for("auth.dashboard"), code=303)


class AuthController(BaseController, MethodView):
    def get(self):
        return self.render("auth/login.html")

    def post(self):
        self.requireCsrf()
        email = request.form.get("email", "")
        account = user_account.authenticate(
            current_app.extensions["database"], email, request.form.get("password", "")
        )
        if account is None:
            return self.render("auth/login.html", email=email, error="Email or password is incorrect."), 401
        start_session(*account)
        return redirect(url_for("auth.dashboard"), code=303)


auth.add_url_rule("/register", view_func=RegistrationController.as_view("register"))
auth.add_url_rule("/login", view_func=AuthController.as_view("login"))


@auth.get("/")
def index():
    return redirect(url_for("auth.dashboard" if g.user else "auth.login"))


@auth.get("/dashboard")
def dashboard():
    user = BaseController.requireLogin()
    return BaseController.render("auth/dashboard.html", user=user)


@auth.post("/logout")
def logout():
    user = BaseController.requireLogin()
    BaseController.requireCsrf()
    user_account.logout(current_app.extensions["database"], user["id"], user["session_version"])
    session.clear()
    return redirect(url_for("auth.login"), code=303)
