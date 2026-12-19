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



class ListingManagementTests(unittest.TestCase):
    def setUp(self):
        directory = Path(self.enterContext(TemporaryDirectory()))
        self.database = Database(directory / "test.db")
        self.database.initialize()
        self.recruiter_id = user_account.register(
            self.database, email="owner@example.test", full_name="Owner", password="Example123",
            role="Recruiter", company_name="Acme",
        )
        self.other_id = user_account.register(
            self.database, email="other@example.test", full_name="Other", password="Example123",
            role="Recruiter", company_name="Beta",
        )
        self.student_id = user_account.register(
            self.database, email="student@example.test", full_name="Student", password="Example123", role="Student",
        )
        with self.database.transaction() as connection:
            connection.execute("UPDATE recruiters SET approval = 'Approved'")
        self.fields = {
            "title": "Backend Intern", "kind": "Internship", "description": "Build APIs", "requirements": "Year 3",
            "skills": "Python, SQL", "field": "Software engineering", "location": "Cairo", "mode": "Hybrid",
            "pay": "8,000 EGP per month", "openings": "2", "deadline": cairo_input(timedelta(days=10)),
        }
        errors, self.listing_id = listing.publish_listing(self.database, self.recruiter_id, self.fields, ["Why us?"])
        self.assertEqual(errors, {})

    def apply(self):
        with self.database.transaction() as connection:
            application_id = connection.execute(
                """
                INSERT INTO applications (student_id, listing_id, snapshot_key, snapshot_name, snapshot_mime)
                VALUES (?, ?, 'snapshot-1', 'cv.pdf', 'application/pdf')
                """,
                (self.student_id, self.listing_id),
            ).lastrowid
            connection.execute(
                "INSERT INTO answers (application_id, position, prompt, answer) VALUES (?, 0, 'Why us?', 'Great team')",
                (application_id,),
            )
        return application_id

    def listing_state(self):
        with self.database.connection() as connection:
            row = connection.execute("SELECT state FROM listings WHERE id = ?", (self.listing_id,)).fetchone()
        return row["state"] if row else None

    def test_listing_with_applications_cannot_be_deleted(self):
        self.apply()
        errors = listing.delete_listing(self.database, self.recruiter_id, self.listing_id)
        self.assertIn("delete", errors)
        self.assertEqual(self.listing_state(), "Open")

    def test_listing_without_applications_is_deleted_with_its_questions(self):
        self.assertEqual(listing.delete_listing(self.database, self.recruiter_id, self.listing_id), {})
        self.assertIsNone(self.listing_state())
        with self.database.connection() as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM questions").fetchone()[0], 0)

    def test_other_recruiters_cannot_manage_the_listing(self):
        self.assertIsNone(listing.delete_listing(self.database, self.other_id, self.listing_id))
        self.assertIsNone(listing.change_state(self.database, self.other_id, self.listing_id, "Closed"))
        self.assertIsNone(listing.get_for_edit(self.database, self.other_id, self.listing_id))
        self.assertIsNone(listing.update_listing(self.database, self.other_id, self.listing_id, self.fields, []))
        self.assertEqual(self.listing_state(), "Open")

    def test_closing_keeps_applications_and_reopening_needs_a_future_deadline(self):
        self.apply()
        self.assertEqual(listing.change_state(self.database, self.recruiter_id, self.listing_id, "Closed"), {})
        self.assertEqual(self.listing_state(), "Closed")
        with self.database.connection() as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM applications").fetchone()[0], 1)
            connection.execute("UPDATE listings SET deadline = '2020-01-01T00:00:00.000Z' WHERE id = ?", (self.listing_id,))
            connection.commit()
        self.assertIn("state", listing.change_state(self.database, self.recruiter_id, self.listing_id, "Open"))
        self.assertEqual(self.listing_state(), "Closed")

    def test_editing_updates_the_listing_but_not_submitted_answers(self):
        self.apply()
        changed = self.fields | {"title": "Senior Backend Intern", "openings": "3"}
        self.assertEqual(
            listing.update_listing(self.database, self.recruiter_id, self.listing_id, changed, ["Earliest start date?"]), {}
        )
        values, questions = listing.get_for_edit(self.database, self.recruiter_id, self.listing_id)
        self.assertEqual((values["title"], values["openings"], questions), ("Senior Backend Intern", "3", ["Earliest start date?"]))
        with self.database.connection() as connection:
            answer = connection.execute("SELECT prompt, answer FROM answers").fetchone()
        self.assertEqual(tuple(answer), ("Why us?", "Great team"))

    def test_recruiter_list_shows_status_and_applicant_count(self):
        self.apply()
        [item] = listing.list_for_recruiter(self.database, self.recruiter_id)
        self.assertEqual((item["title"], item["status"], item["applicant_count"]), ("Backend Intern", "Open", 1))
        self.assertEqual(listing.list_for_recruiter(self.database, self.other_id), [])


if __name__ == "__main__":
    unittest.main()