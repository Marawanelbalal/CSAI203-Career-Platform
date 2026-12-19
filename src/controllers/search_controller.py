"""Class-based listing search and detail routes (FR-05)."""

from flask import Blueprint, request
from flask.views import MethodView

from src.controllers.base_controller import BaseController
from src.models.bookmark import Bookmark
from src.models.listing_search import ListingSearch
from src.models.recommendation import ranking_strategy
from src.models.student import get_profile
from flask import current_app

bp = Blueprint("listing_search", __name__)


class SearchController(BaseController, MethodView):
    def get(self):
        self.requireRole(["Student"])
        filters = {key: request.args.get(key, "", type=str) for key in
                   ("kind", "location", "field", "mode", "pay", "deadline")}
        result = ListingSearch.search(
            request.args.get("q", "", type=str), filters,
            request.args.get("page", 1, type=int), request.args.get("sort", "newest", type=str),
        )
        return self.render("search/search.html", {
            "result": result, "filters": filters,
            "query": request.args.get("q", "", type=str),
            "sort": request.args.get("sort", "newest", type=str),
        })


class ListingDetailController(BaseController, MethodView):
    def get(self, listing_id: int):
        student = self.requireRole(["Student"])
        listing = ListingSearch.get_open_listing(listing_id)
        if listing is None:
            from flask import abort
            abort(404)
        return self.render("search/listing.html", {
            "listing": listing, "saved": Bookmark.is_saved(student["id"], listing_id),
        })


class RecommendationController(BaseController, MethodView):
    def get(self):
        student = self.requireRole(["Student"])
        profile = get_profile(current_app.extensions["database"], student["id"]) or {}
        ranking = request.args.get("ranking", "skill")
        if ranking not in ("skill", "deadline"):
            ranking = "skill"
        result = ListingSearch.search(
            page=request.args.get("page", 1, type=int),
            ranking=ranking_strategy(ranking, profile.get("skills")),
        )
        return self.render("search/recommendations.html", {"result": result, "ranking": ranking})


bp.add_url_rule("/listings", view_func=SearchController.as_view("search"), methods=["GET"])
bp.add_url_rule("/listings/<int:listing_id>", view_func=ListingDetailController.as_view("detail"), methods=["GET"])
bp.add_url_rule("/recommendations", view_func=RecommendationController.as_view("recommendations"), methods=["GET"])
