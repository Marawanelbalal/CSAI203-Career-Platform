"""Append-only application status events."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from src.models.time_utils import format_cairo


@dataclass(frozen=True)
class StatusHistoryEntry:
    id: int
    application_id: int
    actor_id: int
    status: str
    comment: str | None
    occurred_at: str
    actor_name: str | None = None

    @property
    def occurred_at_display(self) -> str:
        return format_cairo(self.occurred_at)

    @staticmethod
    def record(
        connection: sqlite3.Connection,
        application_id: int,
        actor_id: int,
        status: str,
        comment: str | None = None,
    ) -> int:
        """Append one event inside the caller's application transaction."""
        cursor = connection.execute(
            "INSERT INTO status_history(application_id, actor_id, status, comment, occurred_at) "
            "VALUES (?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
            (application_id, actor_id, status, comment),
        )
        return int(cursor.lastrowid)

    @staticmethod
    def for_student(
        connection: sqlite3.Connection, student_id: int, application_id: int
    ) -> list[StatusHistoryEntry] | None:
        """Return chronological history if the application belongs to the student.

        ``None`` distinguishes a non-owned/missing application from an empty history.
        """
        owned = connection.execute(
            "SELECT 1 FROM applications WHERE id = ? AND student_id = ?",
            (application_id, student_id),
        ).fetchone()
        if owned is None:
            return None
        rows = connection.execute(
            "SELECT h.id, h.application_id, h.actor_id, h.status, h.comment, h.occurred_at, "
            "u.full_name AS actor_name FROM status_history h JOIN users u ON u.id = h.actor_id "
            "WHERE h.application_id = ? ORDER BY h.occurred_at, h.id",
            (application_id,),
        ).fetchall()
        return [StatusHistoryEntry(**dict(row)) for row in rows]
