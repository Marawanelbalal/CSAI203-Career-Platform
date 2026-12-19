import sqlite3
from datetime import UTC, datetime, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

from src.models.status_history_entry import StatusHistoryEntry
from src.models.time_utils import format_cairo
from src.services.database import Database
from src.services.notification_service import NotificationService

CAIRO = ZoneInfo("Africa/Cairo")
SLOT_FIELDS = ("start", "duration", "mode", "location_or_url")
MODES = ("In person", "Online", "Phone")
MIN_MINUTES, MAX_MINUTES = 15, 180
LOCATION_LIMIT = 300
BLOCKING_STATES = ("Proposed", "Accepted", "Reschedule requested")

OWNED_APPLICATION = """
    SELECT applications.id, applications.status, applications.student_id, listings.title
    FROM applications
    JOIN listings ON listings.id = applications.listing_id
    JOIN companies ON companies.id = listings.company_id
    JOIN recruiters ON recruiters.user_id = companies.recruiter_id
    JOIN users ON users.id = recruiters.user_id
    WHERE applications.id = ? AND companies.recruiter_id = ? AND recruiters.approval = 'Approved' AND users.state = 'Active'
"""

OWNED_SLOT = """
    SELECT interview_slots.*, applications.status AS application_status, applications.student_id, listings.title
    FROM interview_slots
    JOIN applications ON applications.id = interview_slots.application_id
    JOIN listings ON listings.id = applications.listing_id
    JOIN companies ON companies.id = listings.company_id
    JOIN recruiters ON recruiters.user_id = companies.recruiter_id
    JOIN users ON users.id = recruiters.user_id
    WHERE interview_slots.id = ? AND companies.recruiter_id = ? AND recruiters.approval = 'Approved' AND users.state = 'Active'
"""


def utc_text(moment: datetime) -> str:
    return moment.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def cairo_input(utc_value: str) -> str:
    return datetime.fromisoformat(utc_value.replace("Z", "+00:00")).astimezone(CAIRO).strftime("%Y-%m-%dT%H:%M")


def cairo_now_input() -> str:
    return datetime.now(CAIRO).strftime("%Y-%m-%dT%H:%M")


def validate_slot(fields: dict[str, str]) -> tuple[dict, dict[str, str]]:
    values = {field: (fields.get(field) or "").strip() for field in SLOT_FIELDS}
    errors = {}

    try:
        start = datetime.strptime(values["start"], "%Y-%m-%dT%H:%M").replace(tzinfo=CAIRO)
    except ValueError:
        start = None
        errors["start"] = "Choose the interview date and time."
    if start is not None and start <= datetime.now(UTC):
        errors["start"] = "Choose a time in the future."

    if not values["duration"].isdigit() or not MIN_MINUTES <= int(values["duration"]) <= MAX_MINUTES:
        errors["duration"] = f"Enter a duration from {MIN_MINUTES} to {MAX_MINUTES} minutes."
    if values["mode"] not in MODES:
        errors["mode"] = "Choose in person, online, or phone."
    if not values["location_or_url"]:
        errors["location_or_url"] = "Enter the address, meeting link, or phone details."
    elif len(values["location_or_url"]) > LOCATION_LIMIT:
        errors["location_or_url"] = f"Use {LOCATION_LIMIT} characters or fewer."

    if not errors:
        values["start_utc"] = utc_text(start)
        values["end_utc"] = utc_text(start + timedelta(minutes=int(values["duration"])))
    return values, errors


def find_conflict(connection: sqlite3.Connection, recruiter_id: int, student_id: int, values: dict, ignore_slot_id: int = 0) -> str | None:
    overlap = f"""
        SELECT 1 FROM interview_slots
        JOIN applications ON applications.id = interview_slots.application_id
        JOIN listings ON listings.id = applications.listing_id
        JOIN companies ON companies.id = listings.company_id
        WHERE interview_slots.id <> ? AND interview_slots.state IN ({', '.join('?' for _ in BLOCKING_STATES)})
          AND datetime(interview_slots.start_at) < datetime(?)
          AND datetime(interview_slots.start_at, '+' || interview_slots.duration_minutes || ' minutes') > datetime(?)
    """
    window = (ignore_slot_id, *BLOCKING_STATES, values["end_utc"], values["start_utc"])
    if connection.execute(overlap + " AND companies.recruiter_id = ? LIMIT 1", (*window, recruiter_id)).fetchone():
        return "You already have an interview that overlaps this time."
    if connection.execute(overlap + " AND applications.student_id = ? LIMIT 1", (*window, student_id)).fetchone():
        return "The student is not available at this time. Choose another time."
    return None


def notify_student(connection: sqlite3.Connection, student_id: int, slot_id: int, message: str) -> None:
    NotificationService.notify(connection, student_id, f"interview:{slot_id}:{uuid4().hex}", message)


def get_application(database: Database, recruiter_id: int, application_id: int) -> dict | None:
    with database.connection() as connection:
        row = connection.execute(OWNED_APPLICATION, (application_id, recruiter_id)).fetchone()
    return dict(row) if row else None


def schedule(database: Database, recruiter_id: int, application_id: int, fields: dict[str, str]) -> tuple[dict[str, str] | None, int | None]:
    values, errors = validate_slot(fields)
    with database.transaction() as connection:
        application = connection.execute(OWNED_APPLICATION, (application_id, recruiter_id)).fetchone()
        if application is None:
            return None, None
        if application["status"] != "Shortlisted":
            return {"form": "Only shortlisted applications can be scheduled for an interview."}, None
        if errors:
            return errors, None
        conflict = find_conflict(connection, recruiter_id, application["student_id"], values)
        if conflict:
            return {"start": conflict}, None

        slot_id = connection.execute(
            "INSERT INTO interview_slots (application_id, start_at, duration_minutes, mode, location_or_url) VALUES (?, ?, ?, ?, ?)",
            (application_id, values["start_utc"], int(values["duration"]), values["mode"], values["location_or_url"]),
        ).lastrowid
        connection.execute("UPDATE applications SET status = 'Interview Scheduled' WHERE id = ?", (application_id,))
        StatusHistoryEntry.record(connection, application_id, recruiter_id, "Interview Scheduled")
        notify_student(
            connection, application["student_id"], slot_id,
            f"You are invited to an interview for “{application['title']}” on {format_cairo(values['start_utc'])}.",
        )
    return {}, slot_id


def upcoming_for_recruiter(database: Database, recruiter_id: int) -> list[dict]:
    with database.connection() as connection:
        rows = connection.execute(
            """
            SELECT interview_slots.*, applications.status AS application_status, listings.title, users.full_name
            FROM interview_slots
            JOIN applications ON applications.id = interview_slots.application_id
            JOIN users ON users.id = applications.student_id
            JOIN listings ON listings.id = applications.listing_id
            JOIN companies ON companies.id = listings.company_id
            WHERE companies.recruiter_id = ? AND interview_slots.state <> 'Canceled'
              AND datetime(interview_slots.start_at, '+' || interview_slots.duration_minutes || ' minutes') >= datetime('now')
            ORDER BY datetime(interview_slots.start_at), interview_slots.id
            """,
            (recruiter_id,),
        ).fetchall()
    slots = []
    for row in rows:
        slot = dict(row)
        slot["start_display"] = format_cairo(slot["start_at"])
        slots.append(slot)
    return slots


def get_for_edit(database: Database, recruiter_id: int, slot_id: int) -> dict | None:
    with database.connection() as connection:
        row = connection.execute(OWNED_SLOT + " AND interview_slots.state <> 'Canceled'", (slot_id, recruiter_id)).fetchone()
    if row is None:
        return None
    return {
        "start": cairo_input(row["start_at"]),
        "duration": str(row["duration_minutes"]),
        "mode": row["mode"],
        "location_or_url": row["location_or_url"],
        "title": row["title"],
        "application_id": row["application_id"],
    }


def reschedule(database: Database, recruiter_id: int, slot_id: int, fields: dict[str, str]) -> dict[str, str] | None:
    values, errors = validate_slot(fields)
    with database.transaction() as connection:
        slot = connection.execute(OWNED_SLOT + " AND interview_slots.state <> 'Canceled'", (slot_id, recruiter_id)).fetchone()
        if slot is None:
            return None
        if errors:
            return errors
        conflict = find_conflict(connection, recruiter_id, slot["student_id"], values, ignore_slot_id=slot_id)
        if conflict:
            return {"start": conflict}

        connection.execute(
            """
            UPDATE interview_slots
            SET start_at = ?, duration_minutes = ?, mode = ?, location_or_url = ?, state = 'Proposed', response_comment = NULL,
                updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
            WHERE id = ?
            """,
            (values["start_utc"], int(values["duration"]), values["mode"], values["location_or_url"], slot_id),
        )
        notify_student(
            connection, slot["student_id"], slot_id,
            f"Your interview for “{slot['title']}” was moved to {format_cairo(values['start_utc'])}. Please respond again.",
        )
    return {}


def cancel(database: Database, recruiter_id: int, slot_id: int) -> bool:
    with database.transaction() as connection:
        slot = connection.execute(OWNED_SLOT + " AND interview_slots.state <> 'Canceled'", (slot_id, recruiter_id)).fetchone()
        if slot is None:
            return False
        connection.execute(
            "UPDATE interview_slots SET state = 'Canceled', updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE id = ?",
            (slot_id,),
        )
        if slot["application_status"] == "Interview Scheduled":
            connection.execute("UPDATE applications SET status = 'Shortlisted' WHERE id = ?", (slot["application_id"],))
            StatusHistoryEntry.record(connection, slot["application_id"], recruiter_id, "Shortlisted", "Interview canceled")
        notify_student(connection, slot["student_id"], slot_id, f"Your interview for “{slot['title']}” was canceled.")
    return True