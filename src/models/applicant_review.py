from datetime import date

from src.models.application import STATUSES
from src.models.time_utils import format_cairo
from src.services.database import Database

SORTS = {
    "newest": "applications.submitted_at DESC, applications.id DESC",
    "oldest": "applications.submitted_at ASC, applications.id ASC",
    "name": "users.full_name COLLATE NOCASE ASC, applications.id ASC",
    "status": "applications.status ASC, applications.submitted_at DESC",
}
RECRUITER_STATUSES = tuple(status for status in STATUSES if status != "Withdrawn")

OWNED_LISTING = """
    SELECT listings.id, listings.title, listings.state, listings.removed
    FROM listings
    JOIN companies ON companies.id = listings.company_id
    JOIN recruiters ON recruiters.user_id = companies.recruiter_id
    JOIN users ON users.id = recruiters.user_id
    WHERE listings.id = ? AND companies.recruiter_id = ? AND recruiters.approval = 'Approved' AND users.state = 'Active'
"""

OWNED_APPLICATION = """
    FROM applications
    JOIN listings ON listings.id = applications.listing_id
    JOIN companies ON companies.id = listings.company_id
    JOIN recruiters ON recruiters.user_id = companies.recruiter_id
    JOIN users AS owners ON owners.id = recruiters.user_id
    JOIN users ON users.id = applications.student_id
    LEFT JOIN students ON students.user_id = applications.student_id
    WHERE applications.id = ? AND companies.recruiter_id = ?
      AND recruiters.approval = 'Approved' AND owners.state = 'Active'
"""


def clean_filters(args: dict[str, str]) -> dict[str, str]:
    filters = {
        "status": args.get("status", ""),
        "since": args.get("since", ""),
        "q": (args.get("q") or "").strip(),
        "sort": args.get("sort", "newest"),
    }
    if filters["status"] not in STATUSES:
        filters["status"] = ""
    try:
        date.fromisoformat(filters["since"])
    except ValueError:
        filters["since"] = ""
    if filters["sort"] not in SORTS:
        filters["sort"] = "newest"
    return filters


def list_applicants(database: Database, recruiter_id: int, listing_id: int, filters: dict[str, str]) -> tuple[dict, list[dict]] | None:
    clauses, parameters = ["applications.listing_id = ?"], [listing_id]
    if filters["status"]:
        clauses.append("applications.status = ?")
        parameters.append(filters["status"])
    if filters["since"]:
        clauses.append("date(applications.submitted_at) >= date(?)")
        parameters.append(filters["since"])
    if filters["q"]:
        clauses.append("(users.full_name LIKE ? COLLATE NOCASE OR students.skills LIKE ? COLLATE NOCASE)")
        parameters += [f"%{filters['q']}%"] * 2

    with database.connection() as connection:
        listing = connection.execute(OWNED_LISTING, (listing_id, recruiter_id)).fetchone()
        if listing is None:
            return None
        rows = connection.execute(
            f"""
            SELECT applications.id, applications.status, applications.submitted_at,
                   users.full_name, users.email, students.university, students.major, students.skills
            FROM applications
            JOIN users ON users.id = applications.student_id
            LEFT JOIN students ON students.user_id = applications.student_id
            WHERE {' AND '.join(clauses)}
            ORDER BY {SORTS[filters['sort']]}
            """,
            parameters,
        ).fetchall()
    applicants = []
    for row in rows:
        applicant = dict(row)
        applicant["submitted_display"] = format_cairo(applicant["submitted_at"])
        applicants.append(applicant)
    return dict(listing), applicants


def get_dossier(database: Database, recruiter_id: int, application_id: int) -> dict | None:
    with database.connection() as connection:
        row = connection.execute(
            """
            SELECT applications.id, applications.status, applications.cover_note, applications.submitted_at,
                   applications.snapshot_name, applications.listing_id, listings.title AS listing_title,
                   users.full_name, users.email, students.university, students.major, students.graduation_year,
                   students.phone, students.skills, students.bio, students.gpa
            """ + OWNED_APPLICATION,
            (application_id, recruiter_id),
        ).fetchone()
        if row is None:
            return None
        answers = connection.execute(
            "SELECT prompt, answer FROM answers WHERE application_id = ? ORDER BY position", (application_id,)
        ).fetchall()
        history = connection.execute(
            """
            SELECT status_history.status, status_history.comment, status_history.occurred_at, users.full_name AS actor_name
            FROM status_history JOIN users ON users.id = status_history.actor_id
            WHERE status_history.application_id = ?
            ORDER BY status_history.occurred_at, status_history.id
            """,
            (application_id,),
        ).fetchall()
    dossier = dict(row)
    dossier["submitted_display"] = format_cairo(dossier["submitted_at"])
    dossier["answers"] = [dict(answer) for answer in answers]
    dossier["history"] = [dict(entry) | {"occurred_display": format_cairo(entry["occurred_at"])} for entry in history]
    return dossier


def get_snapshot(database: Database, recruiter_id: int, application_id: int) -> dict | None:
    with database.connection() as connection:
        row = connection.execute(
            "SELECT applications.snapshot_key, applications.snapshot_name, applications.snapshot_mime " + OWNED_APPLICATION,
            (application_id, recruiter_id),
        ).fetchone()
    return dict(row) if row else None