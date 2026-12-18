from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from src.models.application import Application, ApplicationError
from src.models.interview import Interview, InterviewError
from tests.portal_case import PortalRouteCase
from tests.rabie_fixtures import RabieDatabaseCase


class ValidationRouteTests(PortalRouteCase):
    def test_registration_rejects_numbers_in_full_name(self):
        invalid = self.signup(full_name="Student 123")
        self.assertEqual(invalid.status_code, 422)
        self.assertIn(b"Your full name cannot contain numbers.", invalid.data)

        self.client = self.app.test_client()
        valid = self.signup(full_name="Test Student")
        self.assertEqual(valid.status_code, 200)
        self.assertIn(b"Welcome, Test Student", valid.data)

    def test_profile_rejects_numbers_bad_phone_and_long_text(self):
        self.signup()
        invalid = self.post(
            "/profile",
            {
                "full_name": "Test 123",
                "university": "University 2",
                "major": "CS 101",
                "graduation_year": str(date.today().year + 1),
                "phone": "call-me",
                "skills": "12345",
                "bio": "x" * 1001,
                "gpa": "3.5",
            },
            token_url="/profile",
        )
        self.assertEqual(invalid.status_code, 422)
        for message in (
            b"Your full name cannot contain numbers.",
            b"Your university cannot contain numbers.",
            b"Your major cannot contain numbers.",
            b"phone number with 7 to 15 digits",
            b"Skills must include at least one letter.",
            b"Your bio must be 1000 characters or fewer.",
        ):
            self.assertIn(message, invalid.data)

        with self.database.connection() as connection:
            saved = connection.execute("SELECT university, phone FROM students").fetchone()
        self.assertEqual((saved["university"], saved["phone"]), (None, None))

        valid = self.post(
            "/profile",
            {
                "full_name": "Test Student",
                "university": "Zewail City",
                "major": "Computer Science",
                "graduation_year": str(date.today().year + 1),
                "phone": "+201234567890",
                "skills": "Python, SQL",
                "bio": "Short bio",
                "gpa": "3.5",
            },
            token_url="/profile",
        )
        self.assertEqual(valid.status_code, 303)

    def test_company_and_listing_reject_invalid_text_fields(self):
        recruiter_id = self.add_account("recruiter@example.test", "Recruiter", full_name="Recruiter One")
        self.create_company(recruiter_id)
        with self.database.transaction() as connection:
            connection.execute("UPDATE recruiters SET approval = 'Approved' WHERE user_id = ?", (recruiter_id,))
        self.login("recruiter@example.test")

        company = self.post(
            "/company",
            {"name": "12345", "industry": "Software", "location": "Cairo", "contact_email": "not-an-email"},
            token_url="/company",
        )
        self.assertEqual(company.status_code, 422)
        self.assertIn(b"The company name must include at least one letter.", company.data)
        self.assertIn(b"Enter a valid email address.", company.data)

        deadline = (datetime.now(ZoneInfo("Africa/Cairo")) + timedelta(days=10)).strftime("%Y-%m-%dT%H:%M")
        listing = self.post(
            "/recruiter/listings/new",
            {
                "title": "123",
                "kind": "Internship",
                "description": "12345",
                "requirements": "12345",
                "skills": "12345",
                "field": "12345",
                "location": "12345",
                "mode": "On-site",
                "pay": "12345",
                "openings": "2",
                "deadline": deadline,
            },
            token_url="/recruiter/listings/new",
        )
        self.assertEqual(listing.status_code, 422)
        self.assertIn(b"The title must be at least 5 characters.", listing.data)
        self.assertIn(b"The description must include at least one letter.", listing.data)
        self.assertIn(b"The field must include at least one letter.", listing.data)
        with self.database.connection() as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM listings").fetchone()[0], 0)


class TextLimitTests(RabieDatabaseCase):
    def test_answers_and_comments_respect_length_limits(self):
        self.add_screening_question(self.listing_id, "Why this role?")
        with self.assertRaisesRegex(ApplicationError, "2,000 characters"):
            Application.submit(1, self.listing_id, self.resume_id, "", ["x" * 2001])

        application_id = Application.submit(1, self.listing_id, self.resume_id, "", ["Valid answer"])
        with self.assertRaisesRegex(ApplicationError, "500 characters"):
            Application.change_status(2, application_id, "Shortlisted", "x" * 501)

        start_at = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        with self.database.transaction() as connection:
            cursor = connection.execute(
                "INSERT INTO interview_slots(application_id, start_at, duration_minutes, mode, location_or_url, state) "
                "VALUES (?, ?, 30, 'Online', 'https://meet.example.test/interview', 'Proposed')",
                (application_id, start_at),
            )
            interview_id = int(cursor.lastrowid)
        with self.assertRaisesRegex(InterviewError, "500 characters"):
            Interview.respond(1, interview_id, "Declined", "x" * 501)
