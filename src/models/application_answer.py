"""Answer snapshots captured with an application submission."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Sequence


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
        connection.executemany(
            "INSERT INTO answers(application_id, position, prompt, answer) VALUES (?, ?, ?, ?)",
            [
                (application_id, question["position"], question["prompt"], str(answer).strip())
                for question, answer in zip(questions, answers, strict=True)
            ],
        )
