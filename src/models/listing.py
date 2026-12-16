from datetime import UTC, datetime
import re
from zoneinfo import ZoneInfo

from src.models import screening_question
from src.models.validation import label_error, text_error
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
        company = connection.execute(
            """
            SELECT companies.id FROM companies
            JOIN recruiters ON recruiters.user_id = companies.recruiter_id
            JOIN users ON users.id = recruiters.user_id
            WHERE companies.recruiter_id = ? AND recruiters.approval = 'Approved' AND users.state = 'Active'
            """,
            (recruiter_id,),
        ).fetchone()
        if company is None:
            return None, None

        cursor = connection.execute(
            """
            INSERT INTO listings (
                company_id, title, kind, description, requirements, skills, field, location, mode, pay, openings, deadline
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                company["id"], values["title"], values["kind"], values["description"], values["requirements"],
                values["skills"], values["field"], values["location"], values["mode"], values["pay"],
                int(values["openings"]), values["deadline_utc"],
            ),
        )
        screening_question.save_questions(connection, cursor.lastrowid, questions)
    return {}, cursor.lastrowid