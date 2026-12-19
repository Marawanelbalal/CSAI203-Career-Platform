"""Append-only application status events."""

from __future__ import annotations

import csv
import sqlite3
from io import StringIO
from dataclasses import dataclass

from src.models.time_utils import format_cairo
from src.repositories.history import HistoryRepository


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
    def export_csv(database, student_id):
        buffer = StringIO(newline="")
        writer = csv.writer(buffer)
        writer.writerow(["application_id", "listing_id", "status", "occurred_at_utc", "comment"])
        yield buffer.getvalue()
        with database.connection() as connection:
            for application, listing, status, timestamp, comment in HistoryRepository(connection).for_student(student_id):
                if comment and comment.lstrip().startswith(("=", "+", "-", "@")):
                    comment = "'" + comment
                buffer.seek(0)
                buffer.truncate()
                writer.writerow([application, listing, status, timestamp, comment])
                yield buffer.getvalue()

    @staticmethod
    def record(
        connection: sqlite3.Connection,
        application_id: int,
        actor_id: int,
        status: str,
        comment: str | None = None,
    ) -> int:
        """Append one event inside the caller's application transaction."""
        return HistoryRepository(connection).record(application_id, actor_id, status, comment)

    @staticmethod
    def for_student(
        connection: sqlite3.Connection, student_id: int, application_id: int
    ) -> list[StatusHistoryEntry] | None:
        """Return chronological history if the application belongs to the student.

        ``None`` distinguishes a non-owned/missing application from an empty history.
        """
        rows = HistoryRepository(connection).entries(student_id, application_id)
        if rows is None:
            return None
        return [StatusHistoryEntry(**dict(row)) for row in rows]
