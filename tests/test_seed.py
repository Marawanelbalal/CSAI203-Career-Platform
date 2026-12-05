from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src import create_app
from deployment.seed import seed


class SeedDataTests(unittest.TestCase):
    def test_seed_creates_one_admin_two_students_and_two_recruiters_idempotently(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = str(Path(directory) / "seed.db")
            passwords = {
                "CAREER_PORTAL_DATABASE": database_path,
                "SEED_ADMIN_PASSWORD": "Admin1234",
                "SEED_STUDENT_1_PASSWORD": "Student1234",
                "SEED_STUDENT_2_PASSWORD": "Student2234",
                "SEED_RECRUITER_1_PASSWORD": "Recruiter1234",
                "SEED_RECRUITER_2_PASSWORD": "Recruiter2234",
            }
            with patch.dict(os.environ, passwords):
                database = create_app().extensions["database"]
                database.initialize()
                seed()
                seed()
                with database.connection() as connection:
                    counts = connection.execute(
                        "SELECT role, COUNT(*) AS count FROM users GROUP BY role ORDER BY role"
                    ).fetchall()
                    student_count = connection.execute("SELECT COUNT(*) FROM students").fetchone()[0]
                    recruiter_count = connection.execute("SELECT COUNT(*) FROM recruiters").fetchone()[0]
                    company_count = connection.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
            self.assertEqual([(row["role"], row["count"]) for row in counts], [
                ("Administrator", 1), ("Recruiter", 2), ("Student", 2)
            ])
            self.assertEqual((student_count, recruiter_count, company_count), (2, 2, 2))


if __name__ == "__main__":
    unittest.main()
