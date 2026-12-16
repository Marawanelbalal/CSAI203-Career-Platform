"""Shared Flask test-client helpers for Phase 5 route tests."""

from __future__ import annotations

import re
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

import bcrypt

from src import create_app


class PortalRouteCase(unittest.TestCase):
    def setUp(self):
        directory = Path(self.enterContext(TemporaryDirectory()))
        self.app = create_app(
            {"TESTING": True, "SECRET_KEY": "test-only-key", "DATABASE_PATH": directory / "test.db"}
        )
        self.database = self.app.extensions["database"]
        self.database.initialize()
        self.client = self.app.test_client()
        self.password = "Example123"

    def csrf_token(self, url="/login") -> str:
        page = self.client.get(url)
        self.assertEqual(page.status_code, 200, url)
        match = re.search(rb'name="csrf_token" value="([^"]+)"', page.data)
        self.assertIsNotNone(match, f"no CSRF field on {url}")
        return match[1].decode()

    def post(self, url, fields=None, *, token_url=None, **kwargs):
        data = dict(fields or {})
        data["csrf_token"] = self.csrf_token(token_url or url)
        return self.client.post(url, data=data, **kwargs)

    def signup(self, *, email="student@example.test", full_name="Test Student", role="Student", company_name=""):
        return self.post(
            "/register",
            {
                "role": role, "email": email, "full_name": full_name,
                "password": self.password, "company_name": company_name,
            },
            token_url="/register", follow_redirects=True,
        )

    def add_account(self, email: str, role: str, *, full_name: str | None = None) -> int:
        """Insert an account directly for roles the signup form cannot create."""
        password_hash = bcrypt.hashpw(self.password.encode(), bcrypt.gensalt(rounds=4)).decode()
        with self.database.transaction() as connection:
            cursor = connection.execute(
                "INSERT INTO users(email, full_name, password_hash, role) VALUES (?, ?, ?, ?)",
                (email, full_name or role, password_hash, role),
            )
            account_id = int(cursor.lastrowid)
            if role == "Student":
                connection.execute("INSERT INTO students(user_id) VALUES (?)", (account_id,))
            elif role == "Recruiter":
                connection.execute("INSERT INTO recruiters(user_id) VALUES (?)", (account_id,))
        return account_id

    def login(self, email: str, password: str | None = None):
        return self.post(
            "/login", {"email": email, "password": password or self.password}, follow_redirects=True
        )

    def create_company(self, recruiter_id: int, name: str = "Example Company") -> int:
        with self.database.transaction() as connection:
            cursor = connection.execute(
                "INSERT INTO companies(recruiter_id, name) VALUES (?, ?)", (recruiter_id, name)
            )
            return int(cursor.lastrowid)

    def create_listing(
        self, company_id: int, *, title: str = "Python Intern", deadline: str | None = None,
        state: str = "Open", removed: int = 0,
    ) -> int:
        if deadline is None:
            deadline = (
                datetime.now(timezone.utc) + timedelta(days=30)
            ).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        with self.database.transaction() as connection:
            cursor = connection.execute(
                "INSERT INTO listings(company_id, title, kind, description, requirements, skills, field, "
                "location, mode, pay, openings, deadline, state, removed) "
                "VALUES (?, ?, 'Internship', 'Description', 'Requirements', 'Python', 'Software', "
                "'Cairo', 'Hybrid', 'Paid', 1, ?, ?, ?)",
                (company_id, title, deadline, state, removed),
            )
            return int(cursor.lastrowid)
