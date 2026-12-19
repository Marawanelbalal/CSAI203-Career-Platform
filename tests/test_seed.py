import os
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

from deployment.seed import seed
from src import create_app
from src.models.user_account import authenticate


class SeedDataTests(unittest.TestCase):
    def test_seed_can_be_repeated_and_prints_working_logins(self):
        app = create_app({"TESTING": True})
        database = app.extensions["database"]
        with patch.dict(os.environ, {}, clear=True):
            for _ in range(2):
                with redirect_stdout(StringIO()) as output:
                    seed(app)
            for email in ("admin@example.test", "student1@example.test", "recruiter1@example.test"):
                password = next(line.split()[-1] for line in output.getvalue().splitlines() if email in line)
                self.assertIsNotNone(authenticate(database, email, password))
        with database.connection() as db:
            self.assertEqual(dict(db.execute("SELECT role, count(*) FROM users GROUP BY role")),
                             {"Administrator": 1, "Student": 5, "Recruiter": 5})
            self.assertEqual(dict(db.execute("SELECT approval, count(*) FROM recruiters GROUP BY approval")),
                             {"Approved": 4, "Pending": 1})
            self.assertEqual(db.execute("SELECT count(*) FROM listings").fetchone()[0], 100)
            self.assertEqual(db.execute("SELECT count(*) FROM resumes").fetchone()[0], 4)
            self.assertEqual(db.execute("SELECT count(*) FROM applications").fetchone()[0], 7)
            self.assertEqual(db.execute("SELECT count(*) FROM interview_slots").fetchone()[0], 3)
