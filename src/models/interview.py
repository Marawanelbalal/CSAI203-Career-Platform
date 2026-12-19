"""Student interview invitation responses (FR-10)."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from flask import current_app

from src.models.time_utils import format_cairo
from src.services.notification_service import NotificationService
from src.repositories.student_workflows import StudentWorkflowRepository


class InterviewError(ValueError):
    """An interview response was rejected."""


class Interview:
    @staticmethod
    def upcoming_for_student(student_id: int) -> list[dict[str, Any]]:
        db = current_app.extensions["database"]
        with db.connection() as connection:
            rows = StudentWorkflowRepository(connection).upcoming_interviews(student_id)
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
            repository = StudentWorkflowRepository(connection)
            row = repository.interview_response_details(student_id, interview_id)
            if row is None or row["state"] == "Canceled":
                raise InterviewError("Interview invitation not found.")
            if row["state"] == response:
                raise InterviewError("That response is already recorded.")
            repository.record_interview_response(interview_id, response, note or None)
            event_key = f"interview:{interview_id}:response:{uuid4().hex}"
            NotificationService.notify(
                connection,
                row["recruiter_id"],
                event_key,
                f"A student {response.lower()} the interview for listing {row['listing_id']}.",
            )
