"""Saved listings for students (FR-06)."""

from __future__ import annotations

from typing import Any

from flask import current_app

from src.repositories import bookmarks
from src.models.time_utils import format_cairo


class BookmarkError(ValueError):
    """A saved-listing request was rejected by a business rule."""


class Bookmark:
    @staticmethod
    def save(student_id: int, listing_id: int) -> None:
        database = current_app.extensions["database"]
        with database.transaction() as connection:
            listing = bookmarks.open_listing(connection, listing_id)
            if listing is None:
                raise BookmarkError("This listing is no longer open, so it cannot be saved.")
            bookmarks.save(connection, student_id, listing_id)

    @staticmethod
    def remove(student_id: int, listing_id: int) -> None:
        database = current_app.extensions["database"]
        with database.transaction() as connection:
            bookmarks.remove(connection, student_id, listing_id)

    @staticmethod
    def is_saved(student_id: int, listing_id: int) -> bool:
        database = current_app.extensions["database"]
        with database.connection() as connection:
            row = bookmarks.is_saved(connection, student_id, listing_id)
        return row is not None

    @staticmethod
    def for_student(student_id: int) -> list[dict[str, Any]]:
        database = current_app.extensions["database"]
        with database.connection() as connection:
            rows = bookmarks.for_student(connection, student_id)
        saved = []
        for row in rows:
            item = dict(row)
            item["available"] = bool(item["available"])
            item["saved_display"] = format_cairo(item["saved_at"])
            item["deadline_display"] = format_cairo(item["deadline"])
            saved.append(item)
        return saved
