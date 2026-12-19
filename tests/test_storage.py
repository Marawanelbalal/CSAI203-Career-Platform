import sqlite3
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import bcrypt
from werkzeug.datastructures import FileStorage

from src import create_app
from src.models.user_account import RegistrationError, register
from src.services.file_store import FileStore, FileStoreError


class FactoryTests(unittest.TestCase):
    def test_testing_apps_isolate_accounts_and_uploads(self):
        first = create_app({"ENVIRONMENT": "testing"})
        second = create_app({"ENVIRONMENT": "testing"})
        for app in (first, second):
            app.extensions["database"].initialize()
        register(first.extensions["database"], email="one@example.test", full_name="Test User",
                 password="Example123", role="Student")
        with first.app_context():
            key = FileStore.save(FileStorage(stream=BytesIO(b"%PDF-1.7"), filename="cv.pdf"))
        with second.app_context(), self.assertRaises(FileStoreError):
            FileStore.open(key)
        with second.extensions["database"].connection() as db:
            self.assertIsNone(db.execute("SELECT id FROM users").fetchone())

    def test_production_requires_secret_and_secure_cookies(self):
        with self.assertRaises(RuntimeError):
            create_app({"ENVIRONMENT": "production", "SECRET_KEY": ""})
        app = create_app({"ENVIRONMENT": "production", "SECRET_KEY": "test-only", "DEBUG": True})
        self.assertTrue(app.config["SESSION_COOKIE_SECURE"])
        self.assertFalse(app.debug)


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
