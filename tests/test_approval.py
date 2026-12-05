import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from src.models import company, recruiter, user_account
from src.services.database import Database


class RecruiterApprovalTests(unittest.TestCase):
    def setUp(self):
        directory = Path(self.enterContext(TemporaryDirectory()))
        self.database = Database(directory / "test.db")
        self.database.initialize()
        self.recruiter_id = user_account.register(
            self.database, email="recruiter@example.test", full_name="Recruiter", password="Example123",
            role="Recruiter", company_name="Acme",
        )
        with self.database.transaction() as connection:
            self.admin_id = connection.execute(
                "INSERT INTO users (email, full_name, password_hash, role) VALUES (?, ?, ?, ?)",
                ("admin@example.test", "Admin", "not-used", "Administrator"),
            ).lastrowid

    def approval(self):
        with self.database.connection() as connection:
            return dict(connection.execute(
                "SELECT approval, reason, decided_by, decided_at FROM recruiters WHERE user_id = ?",
                (self.recruiter_id,),
            ).fetchone())

    def test_rejection_requires_a_reason(self):
        errors = recruiter.decide(self.database, self.admin_id, self.recruiter_id, "Rejected", "   ")
        self.assertIn("reason", errors)
        self.assertEqual(self.approval()["approval"], "Pending")

    def test_approval_is_recorded_and_cannot_be_decided_again(self):
        self.assertEqual([item["id"] for item in recruiter.list_pending(self.database)], [self.recruiter_id])
        self.assertEqual(recruiter.decide(self.database, self.admin_id, self.recruiter_id, "Approved", ""), {})
        saved = self.approval()
        self.assertEqual((saved["approval"], saved["decided_by"]), ("Approved", self.admin_id))
        self.assertTrue(saved["decided_at"].endswith("Z"))
        self.assertEqual(recruiter.list_pending(self.database), [])
        self.assertIsNone(recruiter.decide(self.database, self.admin_id, self.recruiter_id, "Rejected", "Late"))
        self.assertEqual(self.approval()["approval"], "Approved")

    def test_rejected_recruiter_keeps_reason_and_loses_company_access(self):
        self.assertEqual(
            recruiter.decide(self.database, self.admin_id, self.recruiter_id, "Rejected", "Company not verified"), {}
        )
        self.assertEqual(self.approval()["reason"], "Company not verified")
        self.assertIsNone(company.get_company(self.database, self.recruiter_id))
        self.assertIsNone(company.update_company(self.database, self.recruiter_id, {"name": "New name"}))


if __name__ == "__main__":
    unittest.main()