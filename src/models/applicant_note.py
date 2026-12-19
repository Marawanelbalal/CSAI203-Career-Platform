from src.models.time_utils import format_cairo
from src.repositories.applicant_notes import ApplicantNoteRepository
from src.services.database import Database

BODY_LIMIT = 2000


def get(database: Database, recruiter_id: int, application_id: int) -> dict | None:
    with database.connection() as connection:
        repository = ApplicantNoteRepository(connection)
        if not repository.owns_application(recruiter_id, application_id):
            return None
        note = repository.find(application_id)
    if note is None:
        return {"body": "", "updated_display": None}
    return {"body": note["body"], "updated_display": format_cairo(note["updated_at"])}


def save(database: Database, recruiter_id: int, application_id: int, body: str) -> dict[str, str] | None:
    body = (body or "").strip()
    with database.transaction() as connection:
        repository = ApplicantNoteRepository(connection)
        if not repository.owns_application(recruiter_id, application_id):
            return None
        if not body:
            return {"note": "Write a note before saving."}
        if len(body) > BODY_LIMIT:
            return {"note": f"Keep the note to {BODY_LIMIT} characters or fewer."}
        repository.upsert(application_id, recruiter_id, body)
    return {}