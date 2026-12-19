from datetime import UTC, datetime
import re
from zoneinfo import ZoneInfo

from src.models import screening_question
from src.models.time_utils import format_cairo
from src.models.validation import label_error, text_error
from src.repositories import listing_management
from src.services.database import Database

CAIRO = ZoneInfo("Africa/Cairo")
LISTING_FIELDS = (
    "title", "kind", "description", "requirements", "skills", "field", "location", "mode", "pay", "openings", "deadline",
)
KINDS = ("Internship", "Job")
MODES = ("On-site", "Remote", "Hybrid")
TEXT_LIMITS = {
    "title": 150, "description": 5000, "requirements": 5000, "skills": 500, "field": 80, "location": 120, "pay": 80,
}
TITLE_MIN = 5
MAX_OPENINGS = 1000


def cairo_now_input() -> str:
    return datetime.now(CAIRO).strftime("%Y-%m-%dT%H:%M")


def parse_deadline(value: str) -> str | None:
    try:
        local = datetime.strptime(value, "%Y-%m-%dT%H:%M").replace(tzinfo=CAIRO)
    except ValueError:
        return None
    return local.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def validate_listing(fields: dict[str, str]) -> tuple[dict, dict[str, str]]:
    values = {field: (fields.get(field) or "").strip() for field in LISTING_FIELDS}
    errors = {}

    for field, limit in TEXT_LIMITS.items():
        if not values[field]:
            errors[field] = "This field is required."
        elif len(values[field]) > limit:
            errors[field] = f"Use {limit} characters or fewer."

    title_message = label_error(
        values["title"], "the title", min_length=TITLE_MIN, max_length=TEXT_LIMITS["title"], required=False
    )
    if title_message:
        errors["title"] = title_message
    for field in ("description", "requirements", "skills", "field", "location", "pay"):
        if field in errors or not values[field]:
            continue
        if field in ("description", "requirements"):
            message = text_error(values[field], f"the {field}", max_length=TEXT_LIMITS[field], require_letter=True)
        else:
            message = label_error(values[field], f"the {field}", max_length=TEXT_LIMITS[field], required=False)
        if message:
            errors[field] = message

    if values["kind"] not in KINDS:
        errors["kind"] = "Choose Internship or Job."
    if values["mode"] not in MODES:
        errors["mode"] = "Choose On-site, Remote, or Hybrid."

    if not re.fullmatch(r"[0-9]+", values["openings"]) or not 1 <= int(values["openings"]) <= MAX_OPENINGS:
        errors["openings"] = f"Enter a whole number from 1 to {MAX_OPENINGS}."

    deadline = parse_deadline(values["deadline"])
    if deadline is None:
        errors["deadline"] = "Choose a deadline date and time."
    elif deadline <= datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z"):
        errors["deadline"] = "Choose a deadline in the future."
    return values | {"deadline_utc": deadline}, errors


def publish_listing(
    database: Database, recruiter_id: int, fields: dict[str, str], prompts: list[str]
) -> tuple[dict[str, str] | None, int | None]:
    values, errors = validate_listing(fields)
    questions, question_error = screening_question.clean_prompts(prompts)
    if question_error:
        errors["questions"] = question_error
    if errors:
        return errors, None

    with database.transaction() as connection:
        company = listing_management.approved_company(connection, recruiter_id)
        if company is None:
            return None, None

        listing_id = listing_management.insert(connection, company["id"], values)
        listing_management.save_questions(connection, listing_id, questions)
    return {}, listing_id


def utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def deadline_input(value: str) -> str:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed.astimezone(CAIRO).strftime("%Y-%m-%dT%H:%M")


def display_status(listing: dict) -> str:
    if listing["removed"]:
        return "Removed by an administrator"
    if listing["state"] == "Closed":
        return "Closed"
    if listing["deadline"] <= utc_now():
        return "Deadline passed"
    return "Open"


def list_for_recruiter(database: Database, recruiter_id: int) -> list[dict]:
    with database.connection() as connection:
        rows = listing_management.owned_listings(connection, recruiter_id)
    listings = []
    for row in rows:
        item = dict(row)
        item["status"] = display_status(item)
        item["deadline_display"] = format_cairo(item["deadline"])
        listings.append(item)
    return listings


def get_for_edit(database: Database, recruiter_id: int, listing_id: int) -> tuple[dict, list[str]] | None:
    with database.connection() as connection:
        row = listing_management.editable(connection, recruiter_id, listing_id)
        if row is None:
            return None
        prompts = listing_management.prompts(connection, listing_id)
    values = {field: str(row[field]) for field in LISTING_FIELDS}
    values["deadline"] = deadline_input(row["deadline"])
    return values, prompts


def update_listing(
    database: Database, recruiter_id: int, listing_id: int, fields: dict[str, str], prompts: list[str]
) -> dict[str, str] | None:
    values, errors = validate_listing(fields)
    questions, question_error = screening_question.clean_prompts(prompts)
    if question_error:
        errors["questions"] = question_error

    with database.transaction() as connection:
        if listing_management.editable(connection, recruiter_id, listing_id) is None:
            return None
        if errors:
            return errors
        listing_management.update(connection, listing_id, values)
        listing_management.save_questions(connection, listing_id, questions)
    return {}


def change_state(database: Database, recruiter_id: int, listing_id: int, state: str) -> dict[str, str] | None:
    if state not in ("Open", "Closed"):
        return {"state": "Choose close or reopen."}
    with database.transaction() as connection:
        listing = listing_management.editable(connection, recruiter_id, listing_id)
        if listing is None:
            return None
        if state == "Open" and listing["deadline"] <= utc_now():
            return {"state": "The deadline has passed. Edit the listing and choose a new deadline before reopening it."}
        listing_management.change_state(connection, listing_id, state)
    return {}


def delete_listing(database: Database, recruiter_id: int, listing_id: int) -> dict[str, str] | None:
    with database.transaction() as connection:
        listing = listing_management.owned(connection, recruiter_id, listing_id)
        if listing is None:
            return None
        if listing["applicant_count"]:
            return {"delete": "This listing has applications, so it cannot be deleted. Close it instead."}
        listing_management.delete(connection, listing_id)
    return {}
