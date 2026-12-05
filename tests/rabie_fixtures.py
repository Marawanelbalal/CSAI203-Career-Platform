"""Shared fixtures for Rabie's tests against the repository's real SQLite schema."""

from __future__ import annotations

import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from werkzeug.datastructures import FileStorage

from src import create_app
from src.services.file_store import FileStore


class RabieDatabaseCase(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.root = Path(self._temporary.name)
        self._env = patch.dict(os.environ, {"CAREER_PORTAL_DATABASE": str(self.root / "portal.db")})
        self._env.start()
        self.addCleanup(self._env.stop)

        self.app = create_app()
        self.app.instance_path = str(self.root / "instance")
        Path(self.app.instance_path).mkdir(parents=True, exist_ok=True)
        result = self.app.test_cli_runner().invoke(args=["init-db"])
        self.assertEqual(result.exit_code, 0, result.output)
        self._app_context = self.app.app_context()
        self._app_context.push()
        self.addCleanup(self._app_context.pop)
        self.database = self.app.extensions["database"]

        with self.database.transaction() as connection:
            connection.execute(
                "INSERT INTO users(id,email,full_name,password_hash,role) VALUES "
                "(1,'student@example.test','Test Student','hash','Student'), "
                "(2,'recruiter@example.test','Test Recruiter','hash','Recruiter')"
            )
            connection.execute(
                "INSERT INTO students(user_id, university, major, graduation_year) "
                "VALUES (1, 'Example University', 'Computer Science', 2028)"
            )
            connection.execute("INSERT INTO recruiters(user_id, approval) VALUES (2, 'Approved')")
            connection.execute(
                "INSERT INTO companies(id, recruiter_id, name, contact_email) "
                "VALUES (1, 2, 'Example Company', 'recruiter@example.test')"
            )

        self.resume_bytes = b"%PDF-1.7\n% Rabie test resume\n"
        upload = FileStorage(stream=BytesIO(self.resume_bytes), filename="resume.pdf", content_type="application/pdf")
        self.resume_key = FileStore.save(upload)
        with self.database.transaction() as connection:
            cursor = connection.execute(
                "INSERT INTO resumes(student_id, storage_key, name, mime, size_bytes, is_default) "
                "VALUES (1, ?, 'resume.pdf', 'application/pdf', ?, 1)",
                (self.resume_key, len(self.resume_bytes)),
            )
            self.resume_id = int(cursor.lastrowid)
        self.listing_id = self.create_listing()

    def create_listing(self, *, title: str = "Python Intern", skills: str = "Python", location: str = "Cairo",
                       kind: str = "Internship", mode: str = "Hybrid", pay: str = "Paid") -> int:
        deadline = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        with self.database.transaction() as connection:
            cursor = connection.execute(
                "INSERT INTO listings(company_id, title, kind, description, requirements, skills, field, location, "
                "mode, pay, openings, deadline, state, removed) VALUES (1, ?, ?, 'Description', 'Requirements', ?, "
                "'Software', ?, ?, ?, 1, ?, 'Open', 0)",
                (title, kind, skills, location, mode, pay, deadline),
            )
            return int(cursor.lastrowid)

    def add_screening_question(self, listing_id: int, prompt: str) -> None:
        with self.database.transaction() as connection:
            position = connection.execute(
                "SELECT COALESCE(MAX(position) + 1, 0) FROM questions WHERE listing_id = ?", (listing_id,)
            ).fetchone()[0]
            connection.execute(
                "INSERT INTO questions(listing_id, position, prompt) VALUES (?, ?, ?)",
                (listing_id, position, prompt),
            )
