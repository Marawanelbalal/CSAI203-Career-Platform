"""Search and filtering for eligible internship and job listings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from flask import current_app

from src.models.time_utils import format_cairo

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
               sort: str = "newest") -> ListingPage:
        filters = filters or {}
        page = max(1, int(page))
        clauses = ["l.state = 'Open'", "l.removed = 0", "datetime(l.deadline) >= datetime('now')"]
        params: list[Any] = []
        keyword = (query or "").strip()
        if keyword:
            like = f"%{keyword}%"
            clauses.append("(l.title LIKE ? COLLATE NOCASE OR c.name LIKE ? COLLATE NOCASE OR l.skills LIKE ? COLLATE NOCASE)")
            params.extend((like, like, like))
        for key, column in (("kind", "l.kind"), ("location", "l.location"), ("field", "l.field"),
                            ("mode", "l.mode"), ("pay", "l.pay")):
            value = (filters.get(key) or "").strip()
            if value:
                clauses.append(f"{column} = ? COLLATE NOCASE")
                params.append(value)
        deadline = (filters.get("deadline") or "").strip()
        if deadline:
            clauses.append("date(l.deadline) <= date(?)")
            params.append(deadline)
        where = " AND ".join(clauses)
        order = "datetime(l.deadline) ASC, l.id DESC" if sort == "deadline" else "datetime(l.created_at) DESC, l.id DESC"
        db = current_app.extensions["database"]
        with db.connection() as connection:
            total = connection.execute(
                f"SELECT COUNT(*) FROM listings l JOIN companies c ON c.id = l.company_id WHERE {where}", params
            ).fetchone()[0]
            rows = connection.execute(
                f"SELECT l.*, c.name AS company_name FROM listings l JOIN companies c ON c.id = l.company_id "
                f"WHERE {where} ORDER BY {order} LIMIT ? OFFSET ?",
                [*params, PAGE_SIZE, (page - 1) * PAGE_SIZE],
            ).fetchall()
        pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
        items = []
        for row in rows:
            item = dict(row)
            item["deadline_display"] = format_cairo(item["deadline"])
            items.append(item)
        return ListingPage(items, page, pages, total)

    @staticmethod
    def get_open_listing(listing_id: int) -> dict[str, Any] | None:
        db = current_app.extensions["database"]
        with db.connection() as connection:
            row = connection.execute(
                "SELECT l.*, c.name AS company_name FROM listings l JOIN companies c ON c.id = l.company_id "
                "WHERE l.id = ? AND l.state = 'Open' AND l.removed = 0 AND datetime(l.deadline) >= datetime('now')",
                (listing_id,),
            ).fetchone()
            if row:
                questions = connection.execute(
                    "SELECT position, prompt FROM questions WHERE listing_id = ? ORDER BY position", (listing_id,)
                ).fetchall()
                listing = dict(row)
                listing["deadline_display"] = format_cairo(listing["deadline"])
                listing["questions"] = [dict(question) for question in questions]
            else:
                listing = None
        return listing
