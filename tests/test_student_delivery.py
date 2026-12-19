from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from src.models.application import Application, ApplicationError
from tests.rabie_fixtures import RabieDatabaseCase


class StudentDeliveryTests(RabieDatabaseCase):
    def test_terminal_applications_cannot_be_withdrawn_again(self):
        first = Application.submit(1, self.listing_id, self.resume_id)
        Application.withdraw(1, first)
        with self.assertRaisesRegex(ApplicationError, "no longer"):
            Application.withdraw(1, first)
        second = Application.submit(1, self.listing_id, self.resume_id)
        Application.change_status(2, second, "Rejected", "Position filled")
        with self.assertRaisesRegex(ApplicationError, "no longer"):
            Application.withdraw(1, second)
        self.assertEqual([entry.status for entry in Application.history(1, first)], ["Submitted", "Withdrawn"])

    def test_reopening_cannot_create_two_active_applications(self):
        first = Application.submit(1, self.listing_id, self.resume_id)
        Application.change_status(2, first, "Rejected", "Position filled")
        Application.submit(1, self.listing_id, self.resume_id)
        with self.assertRaisesRegex(ApplicationError, "two active"):
            Application.change_status(2, first, "Shortlisted")
        self.assertEqual([entry.status for entry in Application.history(1, first)], ["Submitted", "Rejected"])

    def test_calendar_download_contains_interview_event(self):
        application_id = Application.submit(1, self.listing_id, self.resume_id)
        start = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
        with self.database.transaction() as connection:
            cursor = connection.execute(
                "INSERT INTO interview_slots(application_id, start_at, duration_minutes, mode, location_or_url, state) "
                "VALUES (?, ?, 45, 'Online', 'https://meet.example.test/room', 'Proposed')",
                (application_id, start),
            )
            interview_id = cursor.lastrowid
        self.app.config["SECRET_KEY"] = "test-only-session-key"
        with self.app.test_client() as client:
            with client.session_transaction() as session:
                session["user_id"] = 1
            with patch("src.controllers.base_controller.BaseController.requireRole", return_value={"id": 1}):
                response = client.get(f"/interviews/{interview_id}/calendar")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/calendar", response.content_type)
        self.assertIn(b"BEGIN:VEVENT", response.data)
        self.assertIn(b"https://meet.example.test/room", response.data)

    def test_recommendation_page_and_status_refresh_markup(self):
        self.app.config["SECRET_KEY"] = "test-only-session-key"
        with self.app.test_client() as client:
            with client.session_transaction() as session:
                session["user_id"] = 1
            with patch("src.controllers.base_controller.BaseController.requireRole", return_value={"id": 1}):
                recommendations = client.get("/recommendations?ranking=deadline")
                applications = client.get("/applications")
        self.assertEqual(recommendations.status_code, 200)
        self.assertIn(b"Nearest deadline", recommendations.data)
        self.assertEqual(applications.status_code, 200)
        self.assertIn(b'http-equiv="refresh" content="45"', applications.data)
