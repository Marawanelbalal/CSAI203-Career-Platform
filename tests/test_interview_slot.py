import unittest
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

from src.models import interview_slot, listing, user_account
from src.services.database import Database


def cairo_input(delta: timedelta) -> str:
    return (datetime.now(ZoneInfo("Africa/Cairo")) + delta).strftime("%Y-%m-%dT%H:%M")


class InterviewSchedulingTests(unittest.TestCase):
    def setUp(self):
        directory = Path(self.enterContext(TemporaryDirectory()))
        self.database = Database(directory / "test.db")
        self.database.initialize()
        self.recruiter_id = self.register("owner@example.test", "Recruiter", "Acme")
        self.other_id = self.register("other@example.test", "Recruiter", "Beta")
        self.student_id = self.register("student@example.test", "Student")
        self.second_student_id = self.register("second@example.test", "Student")
        with self.database.transaction() as connection:
            connection.execute("UPDATE recruiters SET approval = 'Approved'")
        self.application_id = self.application(self.recruiter_id, self.student_id, "Backend Intern", "one")
        self.second_application_id = self.application(self.recruiter_id, self.second_student_id, "Data Intern", "two")
        self.slot = {"start": cairo_input(timedelta(days=3)), "duration": "60", "mode": "Online", "location_or_url": "https://meet.example/abc"}

    def register(self, email, role, company=""):
        return user_account.register(
            self.database, email=email, full_name=email.split("@")[0], password="Example123", role=role, company_name=company,
        )

    def application(self, recruiter_id, student_id, title, key):
        _, listing_id = listing.publish_listing(self.database, recruiter_id, {
            "title": title, "kind": "Internship", "description": "Build things", "requirements": "Year three",
            "skills": "Python", "field": "Software", "location": "Cairo", "mode": "Hybrid", "pay": "Paid",
            "openings": "1", "deadline": cairo_input(timedelta(days=30)),
        }, [])
        with self.database.transaction() as connection:
            return connection.execute(
                """
                INSERT INTO applications (student_id, listing_id, status, snapshot_key, snapshot_name, snapshot_mime)
                VALUES (?, ?, 'Shortlisted', ?, 'cv.pdf', 'application/pdf')
                """,
                (student_id, listing_id, f"snapshot-{key}"),
            ).lastrowid

    def status(self, application_id):
        with self.database.connection() as connection:
            return connection.execute("SELECT status FROM applications WHERE id = ?", (application_id,)).fetchone()["status"]

    def test_scheduling_sets_status_and_notifies_the_student(self):
        errors, slot_id = interview_slot.schedule(self.database, self.recruiter_id, self.application_id, self.slot)
        self.assertEqual(errors, {})
        self.assertEqual(self.status(self.application_id), "Interview Scheduled")
        with self.database.connection() as connection:
            self.assertEqual(connection.execute("SELECT recipient_id FROM notifications").fetchone()[0], self.student_id)
        [upcoming] = interview_slot.upcoming_for_recruiter(self.database, self.recruiter_id)
        self.assertEqual(upcoming["id"], slot_id)

    def test_past_slots_bad_durations_and_unshortlisted_applications_are_rejected(self):
        for change, field in (({"start": cairo_input(timedelta(hours=-1))}, "start"), ({"duration": "10"}, "duration"), ({"duration": "181"}, "duration")):
            with self.subTest(change=change):
                errors, _ = interview_slot.schedule(self.database, self.recruiter_id, self.application_id, self.slot | change)
                self.assertIn(field, errors)
        interview_slot.schedule(self.database, self.recruiter_id, self.application_id, self.slot)
        errors, _ = interview_slot.schedule(self.database, self.recruiter_id, self.application_id, self.slot)
        self.assertIn("form", errors)
        self.assertEqual(interview_slot.schedule(self.database, self.other_id, self.second_application_id, self.slot), (None, None))

    def test_overlapping_slots_are_rejected_for_the_recruiter(self):
        interview_slot.schedule(self.database, self.recruiter_id, self.application_id, self.slot)
        overlapping = self.slot | {"start": (datetime.strptime(self.slot["start"], "%Y-%m-%dT%H:%M") + timedelta(minutes=30)).strftime("%Y-%m-%dT%H:%M")}
        errors, _ = interview_slot.schedule(self.database, self.recruiter_id, self.second_application_id, overlapping)
        self.assertIn("start", errors)
        later = self.slot | {"start": (datetime.strptime(self.slot["start"], "%Y-%m-%dT%H:%M") + timedelta(minutes=60)).strftime("%Y-%m-%dT%H:%M")}
        self.assertEqual(interview_slot.schedule(self.database, self.recruiter_id, self.second_application_id, later)[0], {})

    def test_student_overlap_with_another_company_is_rejected_without_details(self):
        interview_slot.schedule(self.database, self.recruiter_id, self.application_id, self.slot)
        other_application_id = self.application(self.other_id, self.student_id, "Other Role", "three")
        errors, _ = interview_slot.schedule(self.database, self.other_id, other_application_id, self.slot)
        self.assertEqual(errors, {"start": "The student is not available at this time. Choose another time."})
        self.assertNotIn("Acme", errors["start"])

    def test_cancel_returns_to_shortlisted_only_from_interview_scheduled(self):
        _, slot_id = interview_slot.schedule(self.database, self.recruiter_id, self.application_id, self.slot)
        self.assertTrue(interview_slot.cancel(self.database, self.recruiter_id, slot_id))
        self.assertEqual(self.status(self.application_id), "Shortlisted")

        _, slot_id = interview_slot.schedule(self.database, self.recruiter_id, self.application_id, self.slot)
        with self.database.transaction() as connection:
            connection.execute("UPDATE applications SET status = 'Offer Made' WHERE id = ?", (self.application_id,))
        self.assertTrue(interview_slot.cancel(self.database, self.recruiter_id, slot_id))
        self.assertEqual(self.status(self.application_id), "Offer Made")
        self.assertFalse(interview_slot.cancel(self.database, self.recruiter_id, slot_id))

    def test_reschedule_moves_the_slot_and_resets_the_response(self):
        _, slot_id = interview_slot.schedule(self.database, self.recruiter_id, self.application_id, self.slot)
        with self.database.transaction() as connection:
            connection.execute("UPDATE interview_slots SET state = 'Accepted' WHERE id = ?", (slot_id,))
        moved = self.slot | {"start": cairo_input(timedelta(days=4)), "duration": "45"}
        self.assertEqual(interview_slot.reschedule(self.database, self.recruiter_id, slot_id, moved), {})
        with self.database.connection() as connection:
            row = connection.execute("SELECT state, duration_minutes FROM interview_slots WHERE id = ?", (slot_id,)).fetchone()
        self.assertEqual(tuple(row), ("Proposed", 45))
        self.assertIsNone(interview_slot.reschedule(self.database, self.other_id, slot_id, moved))


if __name__ == "__main__":
    unittest.main()