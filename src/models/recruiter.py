from datetime import UTC, datetime

from src.models.time_utils import format_cairo
from src.services.database import Database
from src.services.notification_service import NotificationService

DECISIONS = ("Approved", "Rejected")
REASON_LIMIT = 500


def list_pending(database: Database) -> list[dict]:
    with database.connection() as connection:
        rows = connection.execute(
            """
            SELECT users.id, users.full_name, users.email, users.created_at, companies.name AS company_name
            FROM recruiters
            JOIN users ON users.id = recruiters.user_id
            LEFT JOIN companies ON companies.recruiter_id = recruiters.user_id
            WHERE recruiters.approval = 'Pending' AND users.state = 'Active'
            ORDER BY users.created_at, users.id
            """
        ).fetchall()
    pending = []
    for row in rows:
        recruiter = dict(row)
        recruiter["registered_display"] = format_cairo(recruiter["created_at"])
        pending.append(recruiter)
    return pending


def get_pending(database: Database, recruiter_id: int) -> dict | None:
    with database.connection() as connection:
        row = connection.execute(
            """
            SELECT users.id, users.full_name, users.email, users.created_at,
                   companies.name AS company_name, companies.industry, companies.size, companies.location,
                   companies.website, companies.description, companies.contact_email
            FROM recruiters
            JOIN users ON users.id = recruiters.user_id
            LEFT JOIN companies ON companies.recruiter_id = recruiters.user_id
            WHERE recruiters.user_id = ? AND recruiters.approval = 'Pending' AND users.state = 'Active'
            """,
            (recruiter_id,),
        ).fetchone()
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
    with database.transaction() as connection:
        updated = connection.execute(
            """
            UPDATE recruiters SET approval = ?, reason = ?, decided_by = ?, decided_at = ?
            WHERE user_id = ? AND approval = 'Pending'
            """,
            (decision, reason if decision == "Rejected" else None, admin_id, decided_at, recruiter_id),
        )
        if updated.rowcount:
            message = (
                "Your recruiter account was approved. You can now publish listings."
                if decision == "Approved"
                else f"Your recruiter account was rejected. Reason: {reason}"
            )
            NotificationService.notify(
                connection, recruiter_id, f"recruiter:{recruiter_id}:decision", message
            )
    if not updated.rowcount:
        return None
    return {}