"""Single write path for in-app notifications (FR-11)."""

from __future__ import annotations

import sqlite3


class NotificationService:
    @staticmethod
    def notify(connection: sqlite3.Connection, recipient_id: int, event_key: str, message: str) -> None:
        connection.execute(
            "INSERT OR IGNORE INTO notifications(recipient_id, event_key, message, created_at) "
            "VALUES (?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
            (recipient_id, event_key, message),
        )
