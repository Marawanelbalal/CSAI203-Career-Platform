from datetime import datetime, timedelta
from io import BytesIO
from zoneinfo import ZoneInfo

from tests.test_applicant_review import ApplicantFixture


class ApplicationRouteTests(ApplicantFixture):
    def test_student_applies_and_sees_recruiter_decision(self):
        self.add_account("candidate@example.test", "Student")
        self.login("candidate@example.test")
        self.post("/profile/resumes", {"resume": (BytesIO(b"%PDF-1.4"), "cv.pdf")})
        apply = f"/listings/{self.listing_id}/apply"
        denied = self.post(apply, {"resume_id": 1}, follow_redirects=True)
        self.assertIn(b"Complete your name", denied.data)
        self.post("/profile", {"full_name": "Mona Hassan", "university": "Zewail City",
                               "major": "Computer Science", "graduation_year": datetime.now().year + 1})
        submitted = self.post(apply, {"resume_id": 1}, follow_redirects=True)
        self.assertRegex(submitted.request.path, r"^/applications/\d+/history$")
        self.assertIn(b"Submitted", submitted.data)
        history = submitted.request.path
        self.login("owner@example.test")
        self.post(history.replace("/history", "/status"), {"status": "Shortlisted"}, token_url="/dashboard")
        self.login("candidate@example.test")
        self.assertIn(b"Shortlisted", self.client.get(history).data)
        self.assertIn(b"Shortlisted", self.client.get("/notifications").data)


def cairo_input(delta: timedelta) -> str:
    return (datetime.now(ZoneInfo("Africa/Cairo")) + delta).strftime("%Y-%m-%dT%H:%M")


LISTING = {
    "title": "Backend Intern", "kind": "Internship", "description": "Build APIs", "requirements": "Year three",
    "skills": "Python", "field": "Software", "location": "Cairo", "mode": "Hybrid", "pay": "8000 EGP",
    "openings": "2", "deadline": cairo_input(timedelta(days=20)), "questions": ["Why us?"],
}


class ListingRouteTests(ApplicantFixture):
    def setUp(self):
        super().setUp()
        self.login("owner@example.test")

    def test_publish_edit_close_reopen_and_delete_through_the_browser_routes(self):
        response = self.post("/recruiter/listings/new", LISTING | {"title": "Bad"}, token_url="/recruiter/listings/new")
        self.assertEqual(response.status_code, 422)
        response = self.post("/recruiter/listings/new", LISTING, token_url="/recruiter/listings/new")
        self.assertEqual((response.status_code, response.headers["Location"]), (303, "/recruiter/listings"))
        with self.database.connection() as connection:
            new_id = connection.execute("SELECT MAX(id) FROM listings").fetchone()[0]

        edit_url = f"/recruiter/listings/{new_id}/edit"
        page = self.client.get(edit_url)
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"Why us?", page.data)
        self.assertEqual(self.post(edit_url, LISTING | {"openings": "0"}, token_url=edit_url).status_code, 422)
        self.assertEqual(self.post(edit_url, LISTING | {"title": "Backend Engineer Intern"}, token_url=edit_url).status_code, 303)

        for state in ("Closed", "Open"):
            self.post(f"/recruiter/listings/{new_id}/state", {"state": state}, token_url="/recruiter/listings")
        mine = self.client.get("/recruiter/listings").data
        self.assertIn(b"Backend Engineer Intern", mine)
        self.assertIn(b"Listing reopened", mine)

        self.post(f"/recruiter/listings/{self.listing_id}/delete", {}, token_url="/recruiter/listings")
        self.assertIn(b"cannot be deleted", self.client.get("/recruiter/listings").data)
        self.post(f"/recruiter/listings/{new_id}/delete", {}, token_url="/recruiter/listings")
        self.assertIn(b"Listing deleted.", self.client.get("/recruiter/listings").data)
        self.assertEqual(self.client.get(edit_url).status_code, 403)

    def test_reopening_after_the_deadline_shows_an_error(self):
        with self.database.transaction() as connection:
            connection.execute(
                "UPDATE listings SET state = 'Closed', deadline = '2020-01-01T00:00:00.000Z' WHERE id = ?", (self.listing_id,)
            )
        self.post(f"/recruiter/listings/{self.listing_id}/state", {"state": "Open"}, token_url="/recruiter/listings")
        self.assertIn(b"The deadline has passed", self.client.get("/recruiter/listings").data)

    def test_company_profile_saves_and_rejects_an_empty_name(self):
        self.assertEqual(self.post("/company", {"name": " "}, token_url="/company").status_code, 422)
        self.assertEqual(self.post("/company", {"name": "Acme Labs", "website": "https://acme.example"}, token_url="/company").status_code, 303)
        self.assertIn(b"Acme Labs", self.client.get("/company").data)


class InterviewRouteTests(ApplicantFixture):
    def setUp(self):
        super().setUp()
        with self.database.transaction() as connection:
            connection.execute("UPDATE applications SET status = 'Shortlisted'")
        self.login("owner@example.test")
        self.slot = {"start": cairo_input(timedelta(days=2)), "duration": "45", "mode": "Online", "location_or_url": "https://meet.example/x"}

    def test_schedule_reschedule_and_cancel_through_the_browser_routes(self):
        url = f"/recruiter/applications/{self.application_id}/interview"
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.post(url, self.slot | {"duration": "5"}, token_url=url).status_code, 422)
        self.assertEqual(self.post(url, self.slot, token_url=url).status_code, 303)
        self.assertIn(b"Only shortlisted", self.client.get(url).data)
        self.assertIn(b"45 min", self.client.get("/recruiter/interviews").data)
        with self.database.connection() as connection:
            slot_id = connection.execute("SELECT id FROM interview_slots").fetchone()[0]

        edit = f"/recruiter/interviews/{slot_id}/edit"
        self.assertEqual(self.client.get(edit).status_code, 200)
        self.assertEqual(self.post(edit, self.slot | {"start": cairo_input(timedelta(hours=-2))}, token_url=edit).status_code, 422)
        self.assertEqual(self.post(edit, self.slot | {"duration": "60"}, token_url=edit).status_code, 303)
        self.assertIn(b"60 min", self.client.get("/recruiter/interviews").data)

        self.assertEqual(self.post(f"/recruiter/interviews/{slot_id}/cancel", {}, token_url="/recruiter/interviews").status_code, 303)
        self.assertIn(b"no upcoming interviews", self.client.get("/recruiter/interviews").data)
        self.assertEqual(self.client.get(edit).status_code, 403)
        self.assertEqual(self.post(f"/recruiter/interviews/{slot_id}/cancel", {}, token_url="/recruiter/interviews").status_code, 403)


class ModerationRouteTests(ApplicantFixture):
    def setUp(self):
        super().setUp()
        self.admin_id = self.add_account("admin@example.test", "Administrator")
        self.login("admin@example.test")

    def test_account_search_suspend_reactivate_and_self_suspension(self):
        page = self.client.get("/admin/accounts?q=mona&role=Student&state=Active")
        self.assertIn(b"student@example.test", page.data)
        self.assertNotIn(b"owner@example.test", page.data)

        self.post(f"/admin/accounts/{self.admin_id}/state", {"state": "Suspended"}, token_url="/admin/accounts")
        self.assertIn(b"cannot suspend your own account", self.client.get("/admin/accounts").data)
        self.post(f"/admin/accounts/{self.student_id}/state", {"state": "Suspended", "reason": "Spam"}, token_url="/admin/accounts")
        self.assertIn(b"Account suspended", self.client.get("/admin/accounts").data)
        self.post(f"/admin/accounts/{self.student_id}/state", {"state": "Active"}, token_url="/admin/accounts")
        audit = self.client.get("/admin/accounts").data
        self.assertIn(b"Reactivated account", audit)
        self.assertEqual(self.post("/admin/accounts/9999/state", {"state": "Suspended"}, token_url="/admin/accounts").status_code, 404)

    def test_listing_remove_and_restore_need_a_reason(self):
        url = f"/admin/listings/{self.listing_id}/visibility"
        self.post(url, {"action": "remove", "reason": ""}, token_url="/admin/listings")
        self.assertIn(b"Enter a reason", self.client.get("/admin/listings").data)
        self.post(url, {"action": "remove", "reason": "Misleading"}, token_url="/admin/listings")
        self.assertIn(b"Python Intern", self.client.get("/admin/listings?visibility=removed").data)
        self.post(url, {"action": "restore", "reason": "Fixed"}, token_url="/admin/listings")
        self.assertIn(b"Python Intern", self.client.get("/admin/listings?visibility=visible&q=python").data)
        self.assertEqual(self.post("/admin/listings/9999/visibility", {"action": "remove", "reason": "x"}, token_url="/admin/listings").status_code, 404)

    def test_recruiter_approval_routes(self):
        pending_id = self.add_account("pending@example.test", "Recruiter")
        self.create_company(pending_id, "Pending Co")
        self.assertIn(b"pending@example.test", self.client.get("/admin/recruiters").data)
        review = f"/admin/recruiters/{pending_id}"
        self.assertIn(b"Pending Co", self.client.get(review).data)
        self.assertEqual(self.post(review, {"decision": "Rejected", "reason": ""}, token_url=review).status_code, 422)
        self.assertEqual(self.post(review, {"decision": "Approved"}, token_url=review).status_code, 303)
        self.assertEqual(self.client.get(review).status_code, 303)
