"""Search and filtering for eligible internship and job listings."""

from dataclasses import dataclass
from typing import Any

from flask import current_app

from src.models.recommendation import RankingStrategy
from src.models.time_utils import format_cairo
from src.repositories.listings import ListingRepository

PAGE_SIZE = 10


@dataclass(frozen=True)
class ListingPage:
    items: list[dict[str, Any]]
    page: int
    pages: int
    total: int


class ListingSearch:
    @staticmethod
    def search(query: str = "", filters: dict[str, str] | None = None, page: int = 1,
               sort: str = "newest", ranking: RankingStrategy | None = None) -> ListingPage:
        page = max(1, int(page))
        db = current_app.extensions["database"]
        with db.connection() as connection:
            repository = ListingRepository(connection)
            if ranking is None:
                total, rows = repository.search(query, filters or {}, sort, PAGE_SIZE, (page - 1) * PAGE_SIZE)
            else:
                total, rows = repository.search(query, filters or {}, sort)
                ranked = sorted((dict(row) for row in rows), key=ranking.key)
                rows = ranked[(page - 1) * PAGE_SIZE:page * PAGE_SIZE]
        items = []
        for row in rows:
            item = dict(row)
            item["deadline_display"] = format_cairo(item["deadline"])
            items.append(item)
        return ListingPage(items, page, (total + PAGE_SIZE - 1) // PAGE_SIZE, total)

    @staticmethod
    def get_open_listing(listing_id: int) -> dict[str, Any] | None:
        db = current_app.extensions["database"]
        with db.connection() as connection:
            listing = ListingRepository(connection).open_listing(listing_id)
        if listing is not None:
            listing["deadline_display"] = format_cairo(listing["deadline"])
        return listing
