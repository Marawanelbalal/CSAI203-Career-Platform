"""Answer snapshots captured with an application submission."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Sequence
from src.repositories.student_workflows import StudentWorkflowRepository


@dataclass(frozen=True)
class ApplicationAnswerRecord:
    position: int
    prompt: str
    answer: str


class ApplicationAnswer:
    """Persist prompt text as well as answers so listing edits cannot change a dossier."""

    @staticmethod
    def record_all(
        connection: sqlite3.Connection,
        application_id: int,
        questions: Sequence[sqlite3.Row],
        answers: Sequence[str],
    ) -> None:
        if len(questions) != len(answers):
            raise ValueError("Each screening question must have one answer.")
        StudentWorkflowRepository(connection).insert_answers(application_id, questions, answers)
