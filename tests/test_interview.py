from __future__ import annotations

from datetime import datetime, timedelta, timezone
import unittest

from src.models.application import Application
from src.models.interview import Interview, InterviewError
from tests.rabie_fixtures import RabieDatabaseCase


class InterviewResponseTests(RabieDatabaseCase):
    def setUp(self):
        super().setUp()
        self.application_id = Application.submit(1, self.listing_id, self.resume_id)
        start_at = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        with self.database.transaction() as connection:
            cursor = connection.execute(
                "INSERT INTO interview_slots(application_id, start_at, duration_minutes, mode, location_or_url, state) "
                "VALUES (?, ?, 30, 'Online', 'https://meet.example.test/interview', 'Proposed')",
                (self.application_id, start_at),
            )
            self.interview_id = int(cursor.lastrowid)

    def test_student_can_accept_decline_or_request_reschedule_with_comment(self):
        Interview.respond(1, self.interview_id, "Reschedule requested", "I have an exam at that time.")
        with self.database.connection() as connection:
            interview = connection.execute("SELECT state, response_comment FROM interview_slots WHERE id = ?", (self.interview_id,)).fetchone()
            notification = connection.execute(
                "SELECT recipient_id, message FROM notifications WHERE event_key LIKE 'interview:%'"
            ).fetchone()
        self.assertEqual((interview["state"], interview["response_comment"]), ("Reschedule requested", "I have an exam at that time."))
        self.assertEqual(notification["recipient_id"], 2)
        self.assertIn("reschedule requested", notification["message"])

    def test_reschedule_comment_and_application_ownership_are_required(self):
        with self.assertRaisesRegex(InterviewError, "Add a comment"):
            Interview.respond(1, self.interview_id, "Reschedule requested")
        with self.assertRaisesRegex(InterviewError, "not found"):
            Interview.respond(2, self.interview_id, "Accepted")
        self.assertEqual(Interview.upcoming_for_student(1)[0]["id"], self.interview_id)


if __name__ == "__main__":
    unittest.main()
