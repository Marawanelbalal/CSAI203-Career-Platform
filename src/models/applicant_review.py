from datetime import date

from src.models.application import STATUSES
from src.models.time_utils import format_cairo
from src.repositories import applicants
from src.services.database import Database
from src.services.file_store import FileStore, FileStoreError

RECRUITER_STATUSES = tuple(status for status in STATUSES if status != "Withdrawn")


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
    if filters["sort"] not in applicants.SORTS:
        filters["sort"] = "newest"
    return filters


def list_applicants(database: Database, recruiter_id: int, listing_id: int, filters: dict[str, str]) -> tuple[dict, list[dict]] | None:
    with database.connection() as connection:
        listing = applicants.owned_listing(connection, listing_id, recruiter_id)
        if listing is None:
            return None
        rows = applicants.for_listing(connection, listing_id, filters)
    results = []
    for row in rows:
        applicant = dict(row)
        applicant["submitted_display"] = format_cairo(applicant["submitted_at"])
        results.append(applicant)
    return dict(listing), results


def get_dossier(database: Database, recruiter_id: int, application_id: int) -> dict | None:
    with database.connection() as connection:
        row = applicants.dossier(connection, application_id, recruiter_id)
        if row is None:
            return None
        answers = applicants.answers(connection, application_id)
        history = applicants.history(connection, application_id)
    dossier = dict(row)
    dossier["submitted_display"] = format_cairo(dossier["submitted_at"])
    dossier["answers"] = [dict(answer) for answer in answers]
    dossier["history"] = [dict(entry) | {"occurred_display": format_cairo(entry["occurred_at"])} for entry in history]
    return dossier


def get_snapshot(database: Database, recruiter_id: int, application_id: int) -> dict | None:
    with database.connection() as connection:
        row = applicants.snapshot(connection, application_id, recruiter_id)
    if row is None:
        return None
    try:
        stream = FileStore.open(row["snapshot_key"])
    except FileStoreError as error:
        raise FileNotFoundError from error
    return {"stream": stream, "mime": row["snapshot_mime"], "name": row["snapshot_name"]}
