"""Student saved-listing routes (FR-06)."""

from flask import Blueprint, flash, redirect, url_for
from flask.views import MethodView

from src.controllers.base_controller import BaseController
from src.models.bookmark import Bookmark, BookmarkError

bp = Blueprint("saved", __name__)


class SavedListingsController(BaseController, MethodView):
    def get(self):
        student = self.requireRole("Student")
        return self.render("search/saved.html", {"saved": Bookmark.for_student(student["id"])})


class SaveListingController(BaseController, MethodView):
    def post(self, listing_id: int):
        student = self.requireRole("Student")
        self.requireCsrf()
        try:
            Bookmark.save(student["id"], listing_id)
        except BookmarkError as error:
            flash(str(error), "error")
            return redirect(url_for("saved.list"), code=303)
        flash("Listing saved. You can find it under Saved listings.", "success")
        return redirect(url_for("listing_search.detail", listing_id=listing_id), code=303)


class RemoveSavedListingController(BaseController, MethodView):
    def post(self, listing_id: int):
        student = self.requireRole("Student")
        self.requireCsrf()
        Bookmark.remove(student["id"], listing_id)
        flash("Listing removed from your saved listings.", "success")
        return redirect(url_for("saved.list"), code=303)


bp.add_url_rule("/saved-listings", view_func=SavedListingsController.as_view("list"), methods=["GET"])
bp.add_url_rule(
    "/listings/<int:listing_id>/save", view_func=SaveListingController.as_view("save"), methods=["POST"]
)
bp.add_url_rule(
    "/saved-listings/<int:listing_id>/remove",
    view_func=RemoveSavedListingController.as_view("remove"),
    methods=["POST"],
)
