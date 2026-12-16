"""In-app notification inbox queries and read state (FR-11)."""

from __future__ import annotations

from typing import Any

from flask import current_app

from src.models.time_utils import format_cairo

RETENTION_DAYS = 90
_RECENT = f"-{RETENTION_DAYS} days"


class NotificationError(ValueError):
    """A notification action was rejected."""


class Notification:
    @staticmethod
    def inbox(recipient_id: int) -> list[dict[str, Any]]:
        """Return the recipient's notifications from the last 90 days, newest first."""
        database = current_app.extensions["database"]
        with database.connection() as connection:
            rows = connection.execute(
                "SELECT id, message, created_at, read_at FROM notifications "
                "WHERE recipient_id = ? AND datetime(created_at) >= datetime('now', ?) "
                "ORDER BY datetime(created_at) DESC, id DESC",
                (recipient_id, _RECENT),
            ).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            item["created_display"] = format_cairo(item["created_at"])
            item["unread"] = item["read_at"] is None
            items.append(item)
        return items

    @staticmethod
    def unread_count(recipient_id: int) -> int:
        """Count unread notifications still inside the 90-day inbox window."""
        database = current_app.extensions["database"]
        with database.connection() as connection:
            row = connection.execute(
                "SELECT COUNT(*) FROM notifications WHERE recipient_id = ? AND read_at IS NULL "
                "AND datetime(created_at) >= datetime('now', ?)",
                (recipient_id, _RECENT),
            ).fetchone()
        return int(row[0])

    @staticmethod
    def mark_read(recipient_id: int, notification_id: int) -> bool:
        """Mark one of the recipient's notifications read; False if it is not theirs."""
        database = current_app.extensions["database"]
        with database.transaction() as connection:
            updated = connection.execute(
                "UPDATE notifications SET read_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') "
                "WHERE id = ? AND recipient_id = ? AND read_at IS NULL",
                (notification_id, recipient_id),
            )
            if updated.rowcount:
                return True
            owned = connection.execute(
                "SELECT 1 FROM notifications WHERE id = ? AND recipient_id = ?",
                (notification_id, recipient_id),
            ).fetchone()
        return owned is not None

    @staticmethod
    def mark_all_read(recipient_id: int) -> int:
        """Mark every unread notification for the recipient read and return the count changed."""
        database = current_app.extensions["database"]
        with database.transaction() as connection:
            updated = connection.execute(
                "UPDATE notifications SET read_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') "
                "WHERE recipient_id = ? AND read_at IS NULL",
                (recipient_id,),
            )
            return int(updated.rowcount)
