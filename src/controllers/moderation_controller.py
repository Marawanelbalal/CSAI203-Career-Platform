from flask import Blueprint, abort, current_app, flash, redirect, request, url_for
from flask.views import MethodView

from src.controllers.base_controller import BaseController
from src.models import audit_entry, moderation

bp = Blueprint("moderation", __name__, url_prefix="/admin")


class AccountsController(BaseController, MethodView):
    def get(self):
        admin = self.requireRole("Administrator")
        database = current_app.extensions["database"]
        filters = {name: request.args.get(name, "") for name in ("q", "role", "state")}
        return self.render(
            "moderation/accounts.html",
            accounts=moderation.search_accounts(database, filters["q"], filters["role"], filters["state"]),
            filters=filters,
            roles=moderation.ROLES,
            states=moderation.ACCOUNT_STATES,
            audit=audit_entry.recent(database),
            admin_id=admin["id"],
        )


class AccountStateController(BaseController, MethodView):
    def post(self, user_id: int):
        admin = self.requireRole("Administrator")
        self.requireCsrf()
        state = request.form.get("state", "")
        errors = moderation.set_account_state(
            current_app.extensions["database"], admin["id"], user_id, state, request.form.get("reason", "")
        )
        if errors is None:
            abort(404)
        if errors:
            flash(errors["account"], "error")
        else:
            flash("Account suspended. The user is signed out and cannot log in." if state == "Suspended"
                  else "Account reactivated. The user can log in again.")
        return redirect(url_for("moderation.accounts", q=request.form.get("q", "")), code=303)


class ListingsAdminController(BaseController, MethodView):
    def get(self):
        self.requireRole("Administrator")
        filters = {name: request.args.get(name, "") for name in ("q", "visibility")}
        return self.render(
            "moderation/listings_admin.html",
            listings=moderation.search_listings(current_app.extensions["database"], filters["q"], filters["visibility"]),
            filters=filters,
        )


class ListingVisibilityController(BaseController, MethodView):
    def post(self, listing_id: int):
        admin = self.requireRole("Administrator")
        self.requireCsrf()
        removed = request.form.get("action") == "remove"
        errors = moderation.set_listing_removed(
            current_app.extensions["database"], admin["id"], listing_id, removed, request.form.get("reason", "")
        )
        if errors is None:
            abort(404)
        if errors:
            flash(errors["listing"], "error")
        else:
            flash("Listing removed from search. Its applications are kept." if removed
                  else "Listing restored. It appears in search again if it is open and before its deadline.")
        return redirect(url_for("moderation.listings", q=request.form.get("q", "")), code=303)


bp.add_url_rule("/accounts", view_func=AccountsController.as_view("accounts"))
bp.add_url_rule("/accounts/<int:user_id>/state", view_func=AccountStateController.as_view("account_state"))
bp.add_url_rule("/listings", view_func=ListingsAdminController.as_view("listings"))
bp.add_url_rule("/listings/<int:listing_id>/visibility", view_func=ListingVisibilityController.as_view("listing_visibility"))