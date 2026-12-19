import unittest
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

from src.models import listing, moderation, user_account
from src.repositories.listings import ListingRepository
from src.services.database import Database


class ModerationTests(unittest.TestCase):
    def setUp(self):
        directory = Path(self.enterContext(TemporaryDirectory()))
        self.database = Database(directory / "test.db")
        self.database.initialize()
        self.student_id = user_account.register(
            self.database, email="student@example.test", full_name="Student", password="Example123", role="Student",
        )
        self.recruiter_id = user_account.register(
            self.database, email="recruiter@example.test", full_name="Recruiter", password="Example123",
            role="Recruiter", company_name="Acme",
        )
        with self.database.transaction() as connection:
            connection.execute("UPDATE recruiters SET approval = 'Approved'")
            self.admin_id = connection.execute(
                "INSERT INTO users (email, full_name, password_hash, role) VALUES ('admin@example.test', 'Admin', 'x', 'Administrator')"
            ).lastrowid
        deadline = (datetime.now(ZoneInfo("Africa/Cairo")) + timedelta(days=10)).strftime("%Y-%m-%dT%H:%M")
        _, self.listing_id = listing.publish_listing(self.database, self.recruiter_id, {
            "title": "Backend Intern", "kind": "Internship", "description": "Build APIs", "requirements": "Year three",
            "skills": "Python", "field": "Software", "location": "Cairo", "mode": "Hybrid", "pay": "8000 EGP",
            "openings": "2", "deadline": deadline,
        }, [])

    def query(self, sql, *parameters):
        with self.database.connection() as connection:
            return connection.execute(sql, parameters).fetchall()

    def searchable_ids(self):
        with self.database.connection() as connection:
            _, rows = ListingRepository(connection).search("", {}, "newest")
        return [row["id"] for row in rows]

    def test_administrator_cannot_suspend_themselves(self):
        errors = moderation.set_account_state(self.database, self.admin_id, self.admin_id, "Suspended", "")
        self.assertEqual(errors, {"account": "You cannot suspend your own account."})
        self.assertEqual(self.query("SELECT state FROM users WHERE id = ?", self.admin_id)[0]["state"], "Active")
        self.assertEqual(self.query("SELECT COUNT(*) FROM audit_entries")[0][0], 0)

    def test_suspended_user_cannot_log_in_until_reactivated(self):
        self.assertEqual(moderation.set_account_state(self.database, self.admin_id, self.student_id, "Suspended", "Spam"), {})
        self.assertIsNone(user_account.authenticate(self.database, "student@example.test", "Example123"))
        entry = self.query("SELECT actor_id, target_user_id, action, reason, occurred_at FROM audit_entries")[0]
        self.assertEqual(
            (entry["actor_id"], entry["target_user_id"], entry["action"], entry["reason"]),
            (self.admin_id, self.student_id, "Suspended account", "Spam"),
        )
        self.assertTrue(entry["occurred_at"].endswith("Z"))
        self.assertIn("already", moderation.set_account_state(self.database, self.admin_id, self.student_id, "Suspended", "")["account"])

        self.assertEqual(moderation.set_account_state(self.database, self.admin_id, self.student_id, "Active", ""), {})
        self.assertIsNotNone(user_account.authenticate(self.database, "student@example.test", "Example123"))

    def test_removed_listing_leaves_search_keeps_applications_and_returns_when_restored(self):
        with self.database.transaction() as connection:
            connection.execute(
                """
                INSERT INTO applications (student_id, listing_id, snapshot_key, snapshot_name, snapshot_mime)
                VALUES (?, ?, 'snapshot-1', 'cv.pdf', 'application/pdf')
                """,
                (self.student_id, self.listing_id),
            )
        self.assertIn("listing", moderation.set_listing_removed(self.database, self.admin_id, self.listing_id, True, " "))
        self.assertIn(self.listing_id, self.searchable_ids())

        self.assertEqual(moderation.set_listing_removed(self.database, self.admin_id, self.listing_id, True, "Misleading pay"), {})
        self.assertNotIn(self.listing_id, self.searchable_ids())
        self.assertEqual(self.query("SELECT COUNT(*) FROM applications")[0][0], 1)
        recipients = {row["recipient_id"] for row in self.query("SELECT recipient_id FROM notifications WHERE message LIKE '%removed%'")}
        self.assertEqual(recipients, {self.recruiter_id, self.student_id})

        self.assertEqual(moderation.set_listing_removed(self.database, self.admin_id, self.listing_id, False, "Pay corrected"), {})
        self.assertIn(self.listing_id, self.searchable_ids())
        actions = [row["action"] for row in self.query("SELECT action FROM audit_entries ORDER BY id")]
        self.assertEqual(actions, ["Removed listing", "Restored listing"])


if __name__ == "__main__":
    unittest.main()