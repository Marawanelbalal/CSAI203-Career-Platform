"""Timestamp formatting helpers for the portal's Cairo display timezone."""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo


def format_cairo(value: str | None) -> str:
    if not value:
        return ""
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(ZoneInfo("Africa/Cairo")).strftime("%Y-%m-%d %H:%M %Z")
