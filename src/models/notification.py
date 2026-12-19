"""In-app notification inbox queries and read state (FR-11)."""

from __future__ import annotations

from typing import Any

from flask import current_app

from src.repositories import notifications
from src.models.time_utils import format_cairo

RETENTION_DAYS = 90
_RECENT = f"-{RETENTION_DAYS} days"


class Notification:
    @staticmethod
    def inbox(recipient_id: int) -> list[dict[str, Any]]:
        database = current_app.extensions["database"]
        with database.connection() as connection:
            rows = notifications.inbox(connection, recipient_id, _RECENT)
        items = []
        for row in rows:
            item = dict(row)
            item["created_display"] = format_cairo(item["created_at"])
            item["unread"] = item["read_at"] is None
            items.append(item)
        return items

    @staticmethod
    def unread_count(recipient_id: int) -> int:
        database = current_app.extensions["database"]
        with database.connection() as connection:
            row = notifications.unread_count(connection, recipient_id, _RECENT)
        return int(row[0])

    @staticmethod
    def mark_read(recipient_id: int, notification_id: int) -> bool:
        database = current_app.extensions["database"]
        with database.transaction() as connection:
            return notifications.mark_read(connection, recipient_id, notification_id)

    @staticmethod
    def mark_all_read(recipient_id: int) -> int:
        database = current_app.extensions["database"]
        with database.transaction() as connection:
            return notifications.mark_all_read(connection, recipient_id)
