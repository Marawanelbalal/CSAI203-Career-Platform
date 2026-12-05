"""Four standard-library unit tests for Rabie's assigned workflows."""

from __future__ import annotations

import sqlite3
import sys
import types
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch


class TestDatabase:
    def __init__(self):
        self.connection = sqlite3.connect(":memory:", isolation_level=None)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
        self.connection.executescript(schema)

    @contextmanager
    def transaction(self):
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            yield self.connection
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise


_database = None


class Database:
    @classmethod
    def getInstance(cls):
        return _database


class FileStore:
    removed = []
    snapshot_calls = 0

    @classmethod
    def save(cls, upload):
        return "test-resume.pdf"

    @classmethod
    def stageSnapshot(cls, resume_id):
        cls.snapshot_calls += 1
        return f"test-snapshot-{cls.snapshot_calls}.pdf"

    @classmethod
    def discard(cls, key):
        cls.removed.append(key)


database_module = types.ModuleType("src.models.database")
database_module.Database = Database
filestore_module = types.ModuleType("src.models.file_store")
filestore_module.FileStore = FileStore
sys.modules.setdefault("src.models.database", database_module)
sys.modules.setdefault("src.models.file_store", filestore_module)

from src.models.application import Application, ApplicationError  # noqa: E402
from src.models.listing_search import ListingSearch  # noqa: E402


class RabieWorkflowTests(unittest.TestCase):
    def setUp(self):
        global _database
        _database = TestDatabase()
        FileStore.removed.clear()
        FileStore.snapshot_calls = 0
        con = _database.connection
        now = "2099-12-31T23:59:59Z"
        con.execute("INSERT INTO users(id,email,full_name,password_hash,role,created_at) VALUES (1,'s@example.test','Student One','hash','Student',?)", (now,))
        con.execute("INSERT INTO students(user_id,university,major,graduation_year) VALUES (1,'Example University','Computer Science',2028)")
        con.execute("INSERT INTO resumes(id,student_id,storage_key,name,mime,size_bytes,is_default,created_at) VALUES (1,1,'resume.pdf','resume.pdf','application/pdf',100,1,?)", (now,))
        con.execute("INSERT INTO users(id,email,full_name,password_hash,role,created_at) VALUES (2,'r@example.test','Recruiter One','hash','Recruiter',?)", (now,))
        con.execute("INSERT INTO recruiters(user_id,approval) VALUES (2,'Approved')")
        con.execute("INSERT INTO companies(id,recruiter_id,name) VALUES (1,2,'Example Company')")
        con.execute("INSERT INTO listings(id,company_id,title,kind,description,requirements,skills,field,location,mode,pay,openings,deadline,state,removed,created_at) VALUES (1,1,'Python Intern','Internship','Description','Requirements','Python','Software','Cairo','Hybrid','Paid',1,?,'Open',0,?)", (now, now))

    def tearDown(self):
        global _database
        _database.connection.close()
        _database = None

    def test_search_combines_keyword_and_filters(self):
        with patch("src.models.listing_search.format_cairo", side_effect=lambda value: value):
            page = ListingSearch.search("python", {"kind": "Internship", "location": "Cairo", "mode": "Hybrid"})
        self.assertEqual(page.total, 1)
        self.assertEqual(page.items[0]["title"], "Python Intern")
        self.assertEqual(page.pages, 1)

    def test_application_rejects_incomplete_profile_before_snapshot(self):
        _database.connection.execute("UPDATE students SET university = NULL WHERE user_id = 1")
        with self.assertRaisesRegex(ApplicationError, "Complete your name"):
            Application.submit(1, 1, 1)
        self.assertEqual(FileStore.snapshot_calls, 0)

    def test_withdrawal_records_history_and_cannot_repeat(self):
        application_id = Application.submit(1, 1, 1)
        Application.withdraw(1, application_id)
        status = _database.connection.execute("SELECT status FROM applications WHERE id = ?", (application_id,)).fetchone()["status"]
        count = _database.connection.execute("SELECT COUNT(*) FROM status_history WHERE application_id = ?", (application_id,)).fetchone()[0]
        self.assertEqual(status, "Withdrawn")
        self.assertEqual(count, 2)
        with self.assertRaisesRegex(ApplicationError, "can no longer be withdrawn"):
            Application.withdraw(1, application_id)

    def test_status_history_rejects_update_and_delete(self):
        application_id = Application.submit(1, 1, 1)
        with self.assertRaisesRegex(sqlite3.IntegrityError, "immutable"):
            _database.connection.execute("UPDATE status_history SET comment = 'changed' WHERE application_id = ?", (application_id,))
        with self.assertRaisesRegex(sqlite3.IntegrityError, "immutable"):
            _database.connection.execute("DELETE FROM status_history WHERE application_id = ?", (application_id,))


if __name__ == "__main__":
    unittest.main()
