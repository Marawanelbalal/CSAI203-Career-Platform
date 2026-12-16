"""Saved listings for students (FR-06)."""

from __future__ import annotations

from typing import Any

from flask import current_app

from src.models.time_utils import format_cairo


class BookmarkError(ValueError):
    """A saved-listing request was rejected by a business rule."""


class Bookmark:
    @staticmethod
    def save(student_id: int, listing_id: int) -> None:
        """Save an open listing once; saving the same listing again is harmless."""
        database = current_app.extensions["database"]
        with database.transaction() as connection:
            listing = connection.execute(
                "SELECT 1 FROM listings WHERE id = ? AND state = 'Open' AND removed = 0 "
                "AND datetime(deadline) >= datetime('now')",
                (listing_id,),
            ).fetchone()
            if listing is None:
                raise BookmarkError("This listing is no longer open, so it cannot be saved.")
            connection.execute(
                "INSERT OR IGNORE INTO bookmarks(student_id, listing_id) VALUES (?, ?)",
                (student_id, listing_id),
            )

    @staticmethod
    def remove(student_id: int, listing_id: int) -> None:
        """Remove a saved association; removing a missing association is harmless."""
        database = current_app.extensions["database"]
        with database.transaction() as connection:
            connection.execute(
                "DELETE FROM bookmarks WHERE student_id = ? AND listing_id = ?",
                (student_id, listing_id),
            )

    @staticmethod
    def is_saved(student_id: int, listing_id: int) -> bool:
        database = current_app.extensions["database"]
        with database.connection() as connection:
            row = connection.execute(
                "SELECT 1 FROM bookmarks WHERE student_id = ? AND listing_id = ?",
                (student_id, listing_id),
            ).fetchone()
        return row is not None

    @staticmethod
    def for_student(student_id: int) -> list[dict[str, Any]]:
        """Return saved listings newest first, marking whether each is still open."""
        database = current_app.extensions["database"]
        with database.connection() as connection:
            rows = connection.execute(
                """
                SELECT l.id, l.title, l.kind, l.location, l.mode, l.deadline,
                       c.name AS company_name, b.created_at AS saved_at,
                       CASE WHEN l.state = 'Open' AND l.removed = 0
                                 AND datetime(l.deadline) >= datetime('now')
                            THEN 1 ELSE 0 END AS available
                FROM bookmarks b
                JOIN listings l ON l.id = b.listing_id
                JOIN companies c ON c.id = l.company_id
                WHERE b.student_id = ?
                ORDER BY datetime(b.created_at) DESC, l.id DESC
                """,
                (student_id,),
            ).fetchall()
        saved = []
        for row in rows:
            item = dict(row)
            item["available"] = bool(item["available"])
            item["saved_display"] = format_cairo(item["saved_at"])
            item["deadline_display"] = format_cairo(item["deadline"])
            saved.append(item)
        return saved
