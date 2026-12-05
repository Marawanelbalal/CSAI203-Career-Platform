import unittest
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

from src.models import listing, user_account
from src.services.database import Database


def cairo_input(delta: timedelta) -> str:
    return (datetime.now(ZoneInfo("Africa/Cairo")) + delta).strftime("%Y-%m-%dT%H:%M")


class ListingPublishingTests(unittest.TestCase):
    def setUp(self):
        directory = Path(self.enterContext(TemporaryDirectory()))
        self.database = Database(directory / "test.db")
        self.database.initialize()
        self.recruiter_id = user_account.register(
            self.database, email="recruiter@example.test", full_name="Recruiter", password="Example123",
            role="Recruiter", company_name="Acme",
        )
        self.fields = {
            "title": "Backend Intern", "kind": "Internship", "description": "Build APIs", "requirements": "Year 3",
            "skills": "Python, SQL", "field": "Software engineering", "location": "Cairo", "mode": "Hybrid",
            "pay": "8,000 EGP per month", "openings": "2", "deadline": cairo_input(timedelta(days=10)),
        }

    def approve(self):
        with self.database.transaction() as connection:
            connection.execute("UPDATE recruiters SET approval = 'Approved' WHERE user_id = ?", (self.recruiter_id,))

    def listing_count(self):
        with self.database.connection() as connection:
            return connection.execute("SELECT COUNT(*) FROM listings").fetchone()[0]

    def test_pending_recruiter_cannot_publish(self):
        self.assertEqual(listing.publish_listing(self.database, self.recruiter_id, self.fields, []), (None, None))
        self.assertEqual(self.listing_count(), 0)

    def test_invalid_listings_are_rejected_without_saving(self):
        self.approve()
        cases = {
            "title": {"title": "  "},
            "kind": {"kind": "Gig"},
            "mode": {"mode": "Anywhere"},
            "openings": {"openings": "0"},
            "deadline": {"deadline": cairo_input(timedelta(hours=-1))},
        }
        for field, change in cases.items():
            with self.subTest(field=field):
                errors, listing_id = listing.publish_listing(
                    self.database, self.recruiter_id, self.fields | change, []
                )
                self.assertIn(field, errors)
                self.assertIsNone(listing_id)
        errors, _ = listing.publish_listing(self.database, self.recruiter_id, self.fields, ["Question"] * 6)
        self.assertIn("questions", errors)
        self.assertEqual(self.listing_count(), 0)

    def test_valid_listing_is_saved_with_utc_deadline_and_ordered_questions(self):
        self.approve()
        errors, listing_id = listing.publish_listing(
            self.database, self.recruiter_id, self.fields, ["Why us?", "", "  Start date?  "]
        )
        self.assertEqual(errors, {})
        with self.database.connection() as connection:
            saved = connection.execute("SELECT state, deadline FROM listings WHERE id = ?", (listing_id,)).fetchone()
            questions = connection.execute(
                "SELECT position, prompt FROM questions WHERE listing_id = ? ORDER BY position", (listing_id,)
            ).fetchall()
        self.assertEqual(saved["state"], "Open")
        self.assertTrue(saved["deadline"].endswith("Z"))
        self.assertEqual([tuple(row) for row in questions], [(0, "Why us?"), (1, "Start date?")])


if __name__ == "__main__":
    unittest.main()