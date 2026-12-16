"""Single write path for in-app notifications (FR-11).

Every feature that notifies a user calls ``NotificationService.notify`` inside its
own database transaction. The unique ``(recipient_id, event_key)`` constraint and
``INSERT OR IGNORE`` keep at most one notification per event and recipient.
Moderation and interview scheduling call the same helper as the application flow.
"""

from __future__ import annotations

import sqlite3


class NotificationService:
    @staticmethod
    def notify(connection: sqlite3.Connection, recipient_id: int, event_key: str, message: str) -> None:
        """Store one notification for an event, ignoring a repeated event key."""
        connection.execute(
            "INSERT OR IGNORE INTO notifications(recipient_id, event_key, message, created_at) "
            "VALUES (?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
            (recipient_id, event_key, message),
        )
