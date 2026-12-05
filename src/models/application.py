"""Student application submission, withdrawal, tracking, and status history."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from uuid import uuid4

from src.models.database import Database
from src.models.file_store import FileStore
from src.models.time_utils import format_cairo

STATUSES = ("Submitted", "Under Review", "Shortlisted", "Interview Scheduled", "Offer Made", "Rejected", "Withdrawn")
ACTIVE = tuple(status for status in STATUSES if status not in {"Rejected", "Withdrawn"})


class ApplicationError(ValueError):
    """An application operation failed a domain rule."""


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


class Application:
    @staticmethod
    def submit(student_id: int, listing_id: int, resume_id: int, cover_note: str = "",
               answers: list[str] | None = None) -> int:
        note = (cover_note or "").strip()
        if len(note) > 1000:
            raise ApplicationError("Cover note must be 1,000 characters or fewer.")
        answers = answers or []
        db = Database.getInstance()
        with db.transaction() as connection:
            profile = connection.execute(
                "SELECT full_name, university, major, graduation_year FROM users JOIN students ON users.id = students.user_id WHERE user_id = ?",
                (student_id,),
            ).fetchone()
            if profile is None or not all(profile[key] for key in ("full_name", "university", "major", "graduation_year")):
                raise ApplicationError("Complete your name, university, major, and graduation year before applying.")
            listing = connection.execute(
                "SELECT id, company_id FROM listings WHERE id = ? AND state = 'Open' AND removed = 0 AND datetime(deadline) >= datetime('now')",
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
                "SELECT position, prompt FROM questions WHERE listing_id = ? ORDER BY position", (listing_id,)
            ).fetchall()
            if len(answers) != len(questions):
                if questions or answers:
                    raise ApplicationError("Answer every screening question.")
            if any(not str(a).strip() for a in answers):
                raise ApplicationError("Answer every screening question.")

        snapshot_key = FileStore.stageSnapshot(resume_id)
        try:
            with db.transaction() as connection:
                # Re-check eligibility inside the write transaction to close the race with listing closure.
                listing = connection.execute(
                    "SELECT l.id, c.recruiter_id FROM listings l JOIN companies c ON c.id = l.company_id "
                    "WHERE l.id = ? AND l.state = 'Open' AND l.removed = 0 AND datetime(l.deadline) >= datetime('now')",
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
                questions = connection.execute(
                    "SELECT position, prompt FROM questions WHERE listing_id = ? ORDER BY position", (listing_id,)
                ).fetchall()
                if len(answers) != len(questions) or any(not str(a).strip() for a in answers):
                    if questions or answers:
                        raise ApplicationError("Answer every screening question.")
                resume_row = connection.execute(
                    "SELECT name, mime FROM resumes WHERE id = ? AND student_id = ?", (resume_id, student_id)
                ).fetchone()
                if resume_row is None:
                    raise ApplicationError("The selected resume is no longer available.")
                cursor = connection.execute(
                    "INSERT INTO applications(student_id, listing_id, status, snapshot_key, snapshot_name, snapshot_mime, cover_note, submitted_at) "
                    "VALUES (?, ?, 'Submitted', ?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
                    (student_id, listing_id, snapshot_key, resume_row["name"], resume_row["mime"], note or None),
                )
                application_id = int(cursor.lastrowid)
                connection.execute(
                    "INSERT INTO status_history(application_id, actor_id, status, comment, occurred_at) "
                    "VALUES (?, ?, 'Submitted', NULL, strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
                    (application_id, student_id),
                )
                for question, answer in zip(questions, answers):
                    connection.execute(
                        "INSERT INTO answers(application_id, position, prompt, answer) VALUES (?, ?, ?, ?)",
                        (application_id, question["position"], question["prompt"], str(answer).strip()),
                    )
                Application._notify(connection, listing["recruiter_id"], f"application:{application_id}:submitted",
                                    f"A student applied to listing {listing_id}.")
                return application_id
        except Exception:
            FileStore.discard(snapshot_key)
            raise

    @staticmethod
    def _notify(connection: Any, recipient_id: int, event_key: str, message: str) -> None:
        connection.execute(
            "INSERT OR IGNORE INTO notifications(recipient_id, event_key, message, created_at) "
            "VALUES (?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
            (recipient_id, event_key, message),
        )

    @staticmethod
    def withdraw(student_id: int, application_id: int) -> None:
        db = Database.getInstance()
        with db.transaction() as connection:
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
            connection.execute("UPDATE applications SET status = 'Withdrawn' WHERE id = ?", (application_id,))
            connection.execute(
                "INSERT INTO status_history(application_id, actor_id, status, comment, occurred_at) "
                "VALUES (?, ?, 'Withdrawn', NULL, strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
                (application_id, student_id),
            )
            Application._notify(connection, row["recruiter_id"], f"application:{application_id}:withdrawn",
                                f"An application to listing {row['listing_id']} was withdrawn.")

    @staticmethod
    def change_status(recruiter_id: int, application_id: int, status: str, comment: str = "") -> None:
        if status not in STATUSES or status == "Withdrawn":
            raise ApplicationError("Choose a valid recruiter-settable status.")
        comment = (comment or "").strip()
        if status == "Rejected" and not comment:
            raise ApplicationError("A comment is required when rejecting an application.")
        db = Database.getInstance()
        with db.transaction() as connection:
            row = connection.execute(
                "SELECT a.student_id, a.listing_id, a.status FROM applications a JOIN listings l ON l.id = a.listing_id "
                "JOIN companies c ON c.id = l.company_id JOIN recruiters r ON r.user_id = c.recruiter_id "
                "WHERE a.id = ? AND c.recruiter_id = ? AND r.approval = 'Approved'",
                (application_id, recruiter_id),
            ).fetchone()
            if row is None:
                raise ApplicationError("Application not found.")
            if row["status"] == status:
                raise ApplicationError("The application already has that status.")
            if status not in {"Rejected", "Withdrawn"}:
                duplicate = connection.execute(
                    "SELECT 1 FROM applications WHERE student_id = ? AND listing_id = ? AND id <> ? "
                    "AND status NOT IN ('Rejected','Withdrawn') LIMIT 1",
                    (row["student_id"], row["listing_id"], application_id),
                ).fetchone()
                if duplicate:
                    raise ApplicationError("This change would create two active applications for the listing.")
            connection.execute("UPDATE applications SET status = ? WHERE id = ?", (status, application_id))
            connection.execute(
                "INSERT INTO status_history(application_id, actor_id, status, comment, occurred_at) VALUES (?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
                (application_id, recruiter_id, status, comment or None),
            )
            Application._notify(connection, row["student_id"], f"application:{application_id}:status:{uuid4().hex}",
                                f"Your application status changed to {status}.")

    @staticmethod
    def for_student(student_id: int) -> list[dict[str, Any]]:
        db = Database.getInstance()
        with db.transaction() as connection:
            rows = connection.execute(
                "SELECT a.*, l.title, c.name AS company_name FROM applications a JOIN listings l ON l.id = a.listing_id "
                "JOIN companies c ON c.id = l.company_id WHERE a.student_id = ? ORDER BY a.submitted_at DESC",
                (student_id,),
            ).fetchall()
        applications = []
        for row in rows:
            application = dict(row)
            application["submitted_at_display"] = format_cairo(application["submitted_at"])
            applications.append(application)
        return applications

    @staticmethod
    def history(student_id: int, application_id: int) -> list[dict[str, Any]]:
        db = Database.getInstance()
        with db.transaction() as connection:
            rows = connection.execute(
                "SELECT h.status, h.comment, h.occurred_at, u.full_name AS actor_name FROM status_history h "
                "JOIN applications a ON a.id = h.application_id JOIN users u ON u.id = h.actor_id "
                "WHERE a.id = ? AND a.student_id = ? ORDER BY h.occurred_at, h.id",
                (application_id, student_id),
            ).fetchall()
            if not rows and connection.execute(
                "SELECT 1 FROM applications WHERE id = ? AND student_id = ?", (application_id, student_id)
            ).fetchone() is None:
                raise ApplicationError("Application not found.")
        history = []
        for row in rows:
            entry = dict(row)
            entry["occurred_at_display"] = format_cairo(entry["occurred_at"])
            history.append(entry)
        return history

