"""Administrator platform statistics and CSV export (FR-20)."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

from src.models.application import STATUSES
from src.repositories.statistics import statistics
from src.services.database import Database

CAIRO = ZoneInfo("Africa/Cairo")
ROLES = ("Student", "Recruiter", "Administrator")
DEFAULT_DAYS = 30
TOP_LISTINGS = 10


class StatisticsError(ValueError):
    """The requested statistics date range is invalid."""


def default_range(today: date | None = None) -> tuple[str, str]:
    end = today or datetime.now(CAIRO).date()
    start = end - timedelta(days=DEFAULT_DAYS - 1)
    return start.isoformat(), end.isoformat()


def parse_range(start: str, end: str) -> tuple[date, date]:
    start, end = (start or "").strip(), (end or "").strip()
    if not start and not end:
        default_start, default_end = default_range()
        return date.fromisoformat(default_start), date.fromisoformat(default_end)
    if not start or not end:
        raise StatisticsError("Choose both a start date and an end date.")
    try:
        first, last = date.fromisoformat(start), date.fromisoformat(end)
    except ValueError as exc:
        raise StatisticsError("Enter valid dates as YYYY-MM-DD.") from exc
    if first > last:
        raise StatisticsError("The start date must be on or before the end date.")
    return first, last


def _utc_bounds(first: date, last: date) -> tuple[str, str]:
    start = datetime.combine(first, time.min, tzinfo=CAIRO).astimezone(timezone.utc)
    after = datetime.combine(last + timedelta(days=1), time.min, tzinfo=CAIRO).astimezone(timezone.utc)
    return (
        start.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        after.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
    )


@dataclass(frozen=True)
class StatisticsReport:
    start: str
    end: str
    users_by_role: list[dict[str, Any]]
    applications_by_status: list[dict[str, Any]]
    applications_per_listing: list[dict[str, Any]]
    active_listings: int
    scheduled_interviews: int

    @property
    def total_users(self) -> int:
        return sum(row["total"] for row in self.users_by_role)

    @property
    def total_applications(self) -> int:
        return sum(row["total"] for row in self.applications_by_status)

    def as_csv(self) -> str:
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(["Section", "Label", "Value"])
        writer.writerow(["Range", "Start date (Cairo)", self.start])
        writer.writerow(["Range", "End date (Cairo)", self.end])
        for row in self.users_by_role:
            writer.writerow(["Users by role", row["role"], row["total"]])
        for row in self.applications_by_status:
            writer.writerow(["Applications by status", row["status"], row["total"]])
        for row in self.applications_per_listing:
            writer.writerow([
                "Applications per listing",
                f"{row['title']} ({row['company_name']})",
                row["total"],
            ])
        writer.writerow(["Snapshot", "Active listings (current)", self.active_listings])
        writer.writerow(["Snapshot", "Scheduled interviews (current)", self.scheduled_interviews])
        return buffer.getvalue()


class Administrator:
    @staticmethod
    def report(database: Database, start: str = "", end: str = "") -> StatisticsReport:
        first, last = parse_range(start, end)
        since, until = _utc_bounds(first, last)

        with database.connection() as connection:
            role_counts, status_counts, per_listing, active_listings, scheduled_interviews = statistics(
                connection, since, until, TOP_LISTINGS
            )

        return StatisticsReport(
            start=first.isoformat(),
            end=last.isoformat(),
            users_by_role=[{"role": role, "total": role_counts.get(role, 0)} for role in ROLES],
            applications_by_status=[
                {"status": status, "total": status_counts.get(status, 0)} for status in STATUSES
            ],
            applications_per_listing=[dict(row) for row in per_listing],
            active_listings=int(active_listings),
            scheduled_interviews=int(scheduled_interviews),
        )
