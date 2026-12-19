"""Adapt interview records to iCalendar events (FR-22)."""

from datetime import datetime, timedelta, timezone


def _escape(value: str) -> str:
    return (value.replace("\\", "\\\\").replace("\r\n", "\n").replace("\r", "\n")
            .replace("\n", "\\n").replace(";", "\\;").replace(",", "\\,"))


def _fold(line: str) -> str:
    parts = []
    chunk = ""
    for character in line:
        if len((chunk + character).encode("utf-8")) > 75:
            parts.append(chunk)
            chunk = " "
        chunk += character
    parts.append(chunk)
    return "\r\n".join(parts)


class CalendarAdapter:
    @staticmethod
    def export(interview: dict, now: datetime | None = None) -> bytes:
        start = datetime.fromisoformat(interview["start_at"].replace("Z", "+00:00"))
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
        end = start + timedelta(minutes=int(interview["duration_minutes"]))
        stamp = now or datetime.now(timezone.utc)

        def utc(value: datetime) -> str:
            return value.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

        lines = [
            "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Career Portal//Interviews//EN",
            "BEGIN:VEVENT", f"UID:interview-{interview['id']}@career-portal",
            f"DTSTAMP:{utc(stamp)}", f"DTSTART:{utc(start)}", f"DTEND:{utc(end)}",
            "SUMMARY:" + _escape(f"Interview: {interview['title']} — {interview['company_name']}"),
            "LOCATION:" + _escape(interview["location_or_url"] or ""),
            "END:VEVENT", "END:VCALENDAR",
        ]
        return ("\r\n".join(_fold(line) for line in lines) + "\r\n").encode("utf-8")
