"""Student interview invitation responses (FR-10)."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from flask import current_app

from src.models.time_utils import format_cairo
from src.services.notification_service import NotificationService


class InterviewError(ValueError):
    """An interview response was rejected."""


class Interview:
    @staticmethod
    def upcoming_for_student(student_id: int) -> list[dict[str, Any]]:
        db = current_app.extensions["database"]
        with db.connection() as connection:
            rows = connection.execute(
                "SELECT i.*, a.id AS application_id, l.title, c.name AS company_name FROM interview_slots i "
                "JOIN applications a ON a.id = i.application_id JOIN listings l ON l.id = a.listing_id "
                "JOIN companies c ON c.id = l.company_id WHERE a.student_id = ? AND i.state <> 'Canceled' "
                "AND datetime(i.start_at) >= datetime('now') ORDER BY datetime(i.start_at)", (student_id,)
            ).fetchall()
        interviews = []
        for row in rows:
            interview = dict(row)
            interview["start_at_display"] = format_cairo(interview["start_at"])
            interviews.append(interview)
        return interviews

    @staticmethod
    def respond(student_id: int, interview_id: int, response: str, comment: str = "") -> None:
        allowed = {"Accepted", "Declined", "Reschedule requested"}
        if response not in allowed:
            raise InterviewError("Choose accept, decline, or request reschedule.")
        note = (comment or "").strip()
        if response == "Reschedule requested" and not note:
            raise InterviewError("Add a comment when requesting a reschedule.")
        if len(note) > 500:
            raise InterviewError("Comments must be 500 characters or fewer.")
        db = current_app.extensions["database"]
        with db.transaction() as connection:
            row = connection.execute(
                "SELECT i.application_id, l.id AS listing_id, c.recruiter_id, i.state FROM interview_slots i "
                "JOIN applications a ON a.id = i.application_id JOIN listings l ON l.id = a.listing_id "
                "JOIN companies c ON c.id = l.company_id WHERE i.id = ? AND a.student_id = ?",
                (interview_id, student_id),
            ).fetchone()
            if row is None or row["state"] == "Canceled":
                raise InterviewError("Interview invitation not found.")
            if row["state"] == response:
                raise InterviewError("That response is already recorded.")
            connection.execute(
                "UPDATE interview_slots SET state = ?, response_comment = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?",
                (response, note or None, interview_id),
            )
            event_key = f"interview:{interview_id}:response:{uuid4().hex}"
            NotificationService.notify(
                connection,
                row["recruiter_id"],
                event_key,
                f"A student {response.lower()} the interview for listing {row['listing_id']}.",
            )
