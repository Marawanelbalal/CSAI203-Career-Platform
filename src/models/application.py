"""Application submission, withdrawal, tracking, and recruiter status updates."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from uuid import uuid4

from flask import current_app

from src.models.application_answer import ApplicationAnswer
from src.models.status_history_entry import StatusHistoryEntry
from src.services.file_store import FileStore
from src.services.notification_service import NotificationService
from src.models.time_utils import format_cairo

STATUSES = (
    "Submitted", "Under Review", "Shortlisted", "Interview Scheduled",
    "Offer Made", "Rejected", "Withdrawn",
)
ACTIVE_STATUSES = tuple(status for status in STATUSES if status not in {"Rejected", "Withdrawn"})


class ApplicationError(ValueError):
    """An application operation was rejected by a business rule."""


@dataclass(frozen=True)
class ApplicationRecord:
    id: int
    student_id: int
    listing_id: int
    status: str
    snapshot_key: str
    snapshot_name: str
    snapshot_mime: str
    cover_note: str | None
    submitted_at: str


def _database():
    return current_app.extensions["database"]


class Application:
    @staticmethod
    def _notify(connection: Any, recipient_id: int, event_key: str, message: str) -> None:
        NotificationService.notify(connection, recipient_id, event_key, message)

    @classmethod
    def submit(
        cls,
        student_id: int,
        listing_id: int,
        resume_id: int,
        cover_note: str = "",
        answers: list[str] | None = None,
    ) -> int:
        note = (cover_note or "").strip()
        if len(note) > 1000:
            raise ApplicationError("Cover note must be 1,000 characters or fewer.")
        clean_answers = [str(answer).strip() for answer in (answers or [])]
        database = _database()

        with database.connection() as connection:
            profile = connection.execute(
                "SELECT u.full_name, s.university, s.major, s.graduation_year "
                "FROM users u JOIN students s ON s.user_id = u.id WHERE u.id = ?",
                (student_id,),
            ).fetchone()
            if profile is None or not all(
                profile[field] for field in ("full_name", "university", "major", "graduation_year")
            ):
                raise ApplicationError(
                    "Complete your name, university, major, and graduation year before applying."
                )
            listing = connection.execute(
                "SELECT id FROM listings WHERE id = ? AND state = 'Open' AND removed = 0 "
                "AND datetime(deadline) >= datetime('now')",
                (listing_id,),
            ).fetchone()
            if listing is None:
                raise ApplicationError("This listing is closed or past its deadline.")
            resume = connection.execute(
                "SELECT id FROM resumes WHERE id = ? AND student_id = ?", (resume_id, student_id)
            ).fetchone()
            if resume is None:
                raise ApplicationError("Choose one of your resumes.")
            questions = connection.execute(
                "SELECT position, prompt FROM questions WHERE listing_id = ? ORDER BY position",
                (listing_id,),
            ).fetchall()
            cls._validate_answers(questions, clean_answers)

        # Stage outside the DB transaction, then delete the file if any DB step fails.
        snapshot_key = FileStore.stageSnapshot(resume_id)
        try:
            with database.transaction() as connection:
                listing = connection.execute(
                    "SELECT l.id, c.recruiter_id FROM listings l "
                    "JOIN companies c ON c.id = l.company_id "
                    "WHERE l.id = ? AND l.state = 'Open' AND l.removed = 0 "
                    "AND datetime(l.deadline) >= datetime('now')",
                    (listing_id,),
                ).fetchone()
                if listing is None:
                    raise ApplicationError("This listing is closed or past its deadline.")
                duplicate = connection.execute(
                    "SELECT 1 FROM applications WHERE student_id = ? AND listing_id = ? "
                    "AND status NOT IN ('Rejected','Withdrawn') LIMIT 1",
                    (student_id, listing_id),
                ).fetchone()
                if duplicate:
                    raise ApplicationError("You already have an active application for this listing.")
                resume = connection.execute(
                    "SELECT name, mime FROM resumes WHERE id = ? AND student_id = ?",
                    (resume_id, student_id),
                ).fetchone()
                if resume is None:
                    raise ApplicationError("The selected resume is no longer available.")
                questions = connection.execute(
                    "SELECT position, prompt FROM questions WHERE listing_id = ? ORDER BY position",
                    (listing_id,),
                ).fetchall()
                cls._validate_answers(questions, clean_answers)

                cursor = connection.execute(
                    "INSERT INTO applications(student_id, listing_id, status, snapshot_key, snapshot_name, "
                    "snapshot_mime, cover_note, submitted_at) "
                    "VALUES (?, ?, 'Submitted', ?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
                    (student_id, listing_id, snapshot_key, resume["name"], resume["mime"], note or None),
                )
                application_id = int(cursor.lastrowid)
                StatusHistoryEntry.record(connection, application_id, student_id, "Submitted")
                ApplicationAnswer.record_all(connection, application_id, questions, clean_answers)
                cls._notify(
                    connection,
                    listing["recruiter_id"],
                    f"application:{application_id}:submitted",
                    f"A student applied to listing {listing_id}.",
                )
                return application_id
        except Exception as exc:
            FileStore.discard(snapshot_key)
            if "one_active_application" in str(exc) or "applications.student_id, applications.listing_id" in str(exc):
                raise ApplicationError("You already have an active application for this listing.") from exc
            raise

    @staticmethod
    def _validate_answers(questions: list[Any], answers: list[str]) -> None:
        if len(questions) != len(answers) or any(not answer for answer in answers):
            if questions or answers:
                raise ApplicationError("Answer every screening question.")
        if any(len(answer) > 2000 for answer in answers):
            raise ApplicationError("Each answer must be 2,000 characters or fewer.")

    @classmethod
    def withdraw(cls, student_id: int, application_id: int) -> None:
        database = _database()
        with database.transaction() as connection:
            row = connection.execute(
                "SELECT a.status, a.listing_id, c.recruiter_id FROM applications a "
                "JOIN listings l ON l.id = a.listing_id JOIN companies c ON c.id = l.company_id "
                "WHERE a.id = ? AND a.student_id = ?",
                (application_id, student_id),
            ).fetchone()
            if row is None:
                raise ApplicationError("Application not found.")
            if row["status"] in {"Rejected", "Withdrawn"}:
                raise ApplicationError("This application can no longer be withdrawn.")
            connection.execute(
                "UPDATE applications SET status = 'Withdrawn' WHERE id = ?", (application_id,)
            )
            StatusHistoryEntry.record(connection, application_id, student_id, "Withdrawn")
            cls._notify(
                connection,
                row["recruiter_id"],
                f"application:{application_id}:withdrawn",
                f"An application to listing {row['listing_id']} was withdrawn.",
            )

    @classmethod
    def change_status(
        cls, recruiter_id: int, application_id: int, status: str, comment: str = ""
    ) -> None:
        if status not in STATUSES or status == "Withdrawn":
            raise ApplicationError("Choose a valid recruiter-settable status.")
        note = (comment or "").strip()
        if status == "Rejected" and not note:
            raise ApplicationError("A comment is required when rejecting an application.")
        if len(note) > 500:
            raise ApplicationError("Comments must be 500 characters or fewer.")

        database = _database()
        with database.transaction() as connection:
            row = connection.execute(
                "SELECT a.student_id, a.listing_id, a.status FROM applications a "
                "JOIN listings l ON l.id = a.listing_id JOIN companies c ON c.id = l.company_id "
                "JOIN recruiters r ON r.user_id = c.recruiter_id "
                "WHERE a.id = ? AND c.recruiter_id = ? AND r.approval = 'Approved'",
                (application_id, recruiter_id),
            ).fetchone()
            if row is None:
                raise ApplicationError("Application not found.")
            if row["status"] == status:
                raise ApplicationError("The application already has that status.")
            if status in ACTIVE_STATUSES:
                duplicate = connection.execute(
                    "SELECT 1 FROM applications WHERE student_id = ? AND listing_id = ? AND id <> ? "
                    "AND status NOT IN ('Rejected','Withdrawn') LIMIT 1",
                    (row["student_id"], row["listing_id"], application_id),
                ).fetchone()
                if duplicate:
                    raise ApplicationError(
                        "This change would create two active applications for the listing."
                    )
            connection.execute(
                "UPDATE applications SET status = ? WHERE id = ?", (status, application_id)
            )
            StatusHistoryEntry.record(connection, application_id, recruiter_id, status, note or None)
            cls._notify(
                connection,
                row["student_id"],
                f"application:{application_id}:status:{uuid4().hex}",
                f"Your application status changed to {status}.",
            )

    @staticmethod
    def for_student(student_id: int) -> list[dict[str, Any]]:
        database = _database()
        with database.connection() as connection:
            rows = connection.execute(
                "SELECT a.*, l.title, c.name AS company_name FROM applications a "
                "JOIN listings l ON l.id = a.listing_id JOIN companies c ON c.id = l.company_id "
                "WHERE a.student_id = ? ORDER BY a.submitted_at DESC, a.id DESC",
                (student_id,),
            ).fetchall()
        applications = []
        for row in rows:
            application = dict(row)
            application["submitted_at_display"] = format_cairo(application["submitted_at"])
            applications.append(application)
        return applications

    @staticmethod
    def history(student_id: int, application_id: int) -> list[StatusHistoryEntry]:
        database = _database()
        with database.connection() as connection:
            entries = StatusHistoryEntry.for_student(connection, student_id, application_id)
        if entries is None:
            raise ApplicationError("Application not found.")
        return entries
