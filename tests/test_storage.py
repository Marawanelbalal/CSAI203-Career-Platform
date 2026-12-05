import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import bcrypt

from src import create_app
from src.models.user_account import RegistrationError, register


class StorageTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.directory = Path(directory)
        self.enterContext(patch.dict("os.environ", {"CAREER_PORTAL_DATABASE": str(self.directory / "test.db")}))
        self.app = create_app()
        self.database = self.app.extensions["database"]
        result = self.app.test_cli_runner().invoke(args=["init-db"])
        self.assertEqual(result.exit_code, 0, result.output)

    def test_registration_creates_role_profiles_and_survives_reinitialization(self):
        password = "Example123"
        student = register(self.database, email="Student@example.test", full_name="Test Student", password=password, role="Student")
        recruiter = register(self.database, email="recruiter@example.test", full_name="Test Recruiter", password=password, role="Recruiter", company_name=" Microsoft ")
        with self.assertRaises(RegistrationError) as duplicate:
            register(self.database, email="student@example.test", full_name="Duplicate", password=password, role="Recruiter", company_name="Microsoft")
        self.assertEqual(duplicate.exception.field, "email")
        self.database.initialize()

        with self.database.connection() as connection:
            tables = connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
            self.assertEqual(len(tables), 14)
            accounts = connection.execute("SELECT role, state, password_hash FROM users ORDER BY id").fetchall()
            self.assertEqual([(row["role"], row["state"]) for row in accounts], [("Student", "Active"), ("Recruiter", "Active")])
            self.assertTrue(all(bcrypt.checkpw(password.encode(), row["password_hash"].encode()) for row in accounts))
            self.assertNotEqual(accounts[0]["password_hash"], accounts[1]["password_hash"])
            self.assertEqual(connection.execute("SELECT user_id FROM students").fetchone()[0], student)
            self.assertEqual(tuple(connection.execute("SELECT user_id, approval FROM recruiters").fetchone()), (recruiter, "Pending"))
            company = connection.execute("SELECT recruiter_id, name, industry, website FROM companies").fetchone()
            self.assertEqual(tuple(company), (recruiter, "Microsoft", None, None))

    def test_failed_role_profile_rolls_back_account(self):
        with self.database.transaction() as connection:
            connection.execute("""
                CREATE TRIGGER reject_student BEFORE INSERT ON students
                BEGIN SELECT RAISE(ABORT, 'test profile failure'); END
            """)
        with self.assertRaisesRegex(sqlite3.IntegrityError, "test profile failure"):
            register(self.database, email="student@example.test", full_name="Test Student", password="Example123", role="Student")
        with self.database.connection() as connection:
            self.assertEqual(connection.execute("SELECT count(*) FROM users").fetchone()[0], 0)
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute("INSERT INTO students (user_id) VALUES (999)")
