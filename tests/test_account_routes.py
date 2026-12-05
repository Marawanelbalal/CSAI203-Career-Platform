import re
import unittest
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from src import create_app


class AccountRouteTests(unittest.TestCase):
    def setUp(self):
        directory = Path(self.enterContext(TemporaryDirectory()))
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test-only-key", "DATABASE_PATH": directory / "test.db"})
        self.app.extensions["database"].initialize()
        self.client = self.app.test_client()

    def submit(self, url, fields):
        page = self.client.get(url)
        self.assertEqual(page.status_code, 200)
        token = re.search(rb'name="csrf_token" value="([^"]+)"', page.data)[1].decode()
        return self.client.post(url, data={**fields, "csrf_token": token}, follow_redirects=True)

    def signup(self, role="Student", company_name=""):
        return self.submit("/register", {
            "role": role, "email": "person@example.test", "full_name": "Test Person", "password": "Example123",
            "company_name": company_name,
        })

    def test_student_registration_profile_validation_and_logout(self):
        self.assertEqual(self.client.post("/register").status_code, 400)
        self.assertIn(b"Welcome, Test Person", self.signup().data)
        for path, heading in (
            ("/listings", b"Find opportunities"),
            ("/profile/resumes", b"My resumes"),
            ("/applications", b"My applications"),
            ("/interviews", b"Interview invitations"),
        ):
            page = self.client.get(path)
            self.assertEqual(page.status_code, 200, path)
            self.assertIn(heading, page.data)
        self.assertEqual(self.client.post("/profile/resumes").status_code, 400)
        self.assertIn(b"Choose a resume file", self.submit("/profile/resumes", {}).data)
        self.assertEqual(self.signup().status_code, 422)
        valid = {"full_name": "New Name", "university": "Zewail City", "graduation_year": str(date.today().year + 1), "gpa": "3.90"}
        saved = self.submit("/profile", valid)
        self.assertIn(b"Profile saved", saved.data)
        self.assertIn(b"Zewail City", saved.data)
        invalid = self.submit("/profile", {**valid, "graduation_year": "0", "gpa": "NaN"})
        self.assertEqual(invalid.status_code, 422)
        self.assertIn(b'graduation_year-error', invalid.data)
        self.assertIn(b'gpa-error', invalid.data)
        self.assertIn(b'value="3.9"', self.client.get("/profile").data)
        cookie_name = self.app.config["SESSION_COOKIE_NAME"]
        old_cookie = self.client.get_cookie(cookie_name).value
        dashboard = self.client.get("/dashboard")
        self.assertTrue(dashboard.cache_control.no_store)
        token = re.search(rb'name="csrf_token" value="([^"]+)"', dashboard.data)[1].decode()
        self.assertEqual(self.client.post("/logout", data={"csrf_token": token}).status_code, 303)
        self.client.set_cookie(cookie_name, old_cookie)
        self.assertEqual(self.client.get("/dashboard").status_code, 403)

    def test_recruiter_role_lockout_expiry_and_suspension(self):
        missing_company = self.signup("Recruiter")
        self.assertEqual(missing_company.status_code, 422)
        self.assertIn(b'id="company-error"', missing_company.data)
        self.assertIn(b"Pending approval", self.signup("Recruiter", "Microsoft").data)
        self.assertEqual(self.client.get("/profile").status_code, 403)
        self.client = self.app.test_client()
        credentials = {"email": "person@example.test", "password": "Example123"}
        wrong_password = {**credentials, "password": "wrong"}
        for _ in range(5):
            denied = self.submit("/login", wrong_password)
            self.assertEqual(denied.status_code, 401)
        self.assertIn(b"Email or password is incorrect", self.submit("/login", credentials).data)
        with self.app.extensions["database"].transaction() as db:
            db.execute("UPDATE users SET locked_until = ?", ((datetime.now(UTC) - timedelta(seconds=1)).isoformat(),))
        self.assertIn(b"Pending approval", self.submit("/login", credentials).data)
        with self.client.session_transaction() as session:
            session["expires_at"] = 0
        self.assertEqual(self.client.get("/dashboard").status_code, 403)
        with self.app.extensions["database"].transaction() as db:
            db.execute("UPDATE users SET state = 'Suspended'")
        self.assertEqual(self.submit("/login", credentials).status_code, 401)
