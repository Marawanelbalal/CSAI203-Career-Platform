from datetime import UTC, datetime

from src.models.time_utils import format_cairo
from src.repositories import recruiters
from src.services.database import Database
from src.services.notification_service import NotificationService

DECISIONS = ("Approved", "Rejected")
REASON_LIMIT = 500


def list_pending(database: Database) -> list[dict]:
    with database.connection() as connection:
        rows = recruiters.pending(connection)
    pending = []
    for row in rows:
        recruiter = dict(row)
        recruiter["registered_display"] = format_cairo(recruiter["created_at"])
        pending.append(recruiter)
    return pending


def get_pending(database: Database, recruiter_id: int) -> dict | None:
    with database.connection() as connection:
        row = recruiters.pending_details(connection, recruiter_id)
    if row is None:
        return None
    recruiter = dict(row)
    recruiter["registered_display"] = format_cairo(recruiter["created_at"])
    return recruiter


def decide(database: Database, admin_id: int, recruiter_id: int, decision: str, reason: str) -> dict[str, str] | None:
    reason = (reason or "").strip()
    errors = {}
    if decision not in DECISIONS:
        errors["decision"] = "Choose approve or reject."
    elif decision == "Rejected" and not reason:
        errors["reason"] = "Enter a reason before rejecting this recruiter."
    if len(reason) > REASON_LIMIT:
        errors["reason"] = f"Use {REASON_LIMIT} characters or fewer."
    if errors:
        return errors

    decided_at = datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    reason = reason if decision == "Rejected" else None
    with database.transaction() as connection:
        updated = recruiters.decide(connection, admin_id, recruiter_id, decision, reason, decided_at)
        if not updated:
            return None
        message = (
            "Your recruiter account was approved. You can now publish listings."
            if decision == "Approved"
            else f"Your recruiter account was rejected. Reason: {reason}"
        )
        NotificationService.notify(connection, recruiter_id, f"recruiter:{recruiter_id}:decision", message)
    return {}
