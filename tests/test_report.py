"""FR-20 platform statistics: date-range counts, CSV export, validation, and admin access."""

from __future__ import annotations

import csv
import io
from datetime import datetime, timedelta, timezone

from src.models.administrator import CAIRO
from tests.portal_case import PortalRouteCase


class PlatformStatisticsTests(PortalRouteCase):
    def setUp(self):
        super().setUp()
        self.add_account("admin@example.test", "Administrator", full_name="Admin User")
        self.student1 = self.add_account("student1@example.test", "Student")
        self.student2 = self.add_account("student2@example.test", "Student")
        recruiter_id = self.add_account("recruiter@example.test", "Recruiter")
        self.company_id = self.create_company(recruiter_id)
        self.active_listing = self.create_listing(self.company_id, title="Active Intern")
        self.second_listing = self.create_listing(self.company_id, title="Second Active")
        self.create_listing(self.company_id, title="Closed Intern", state="Closed")
        self.create_listing(self.company_id, title="Removed Intern", removed=1)
        past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        self.expired_listing = self.create_listing(self.company_id, title="Expired Intern", deadline=past)

        self.application1 = self.add_application(self.student1, self.active_listing, "Submitted", "-1 days", "a1")
        self.application2 = self.add_application(self.student1, self.second_listing, "Under Review", "-2 days", "a2")
        self.add_application(self.student2, self.active_listing, "Rejected", "-3 days", "a3")
        self.add_application(self.student1, self.expired_listing, "Shortlisted", "-60 days", "a4")

        self.add_interview(self.application1, "+1 days", "Accepted")
        self.add_interview(self.application1, "+2 days", "Canceled")
        self.add_interview(self.application2, "+3 days", "Declined")
        self.add_interview(self.application2, "+45 days", "Proposed")

    def add_application(self, student_id, listing_id, status, age, suffix):
        with self.database.transaction() as connection:
            cursor = connection.execute(
                "INSERT INTO applications(student_id, listing_id, status, snapshot_key, snapshot_name, "
                "snapshot_mime, submitted_at) "
                "VALUES (?, ?, ?, ?, 'cv.pdf', 'application/pdf', strftime('%Y-%m-%dT%H:%M:%fZ','now',?))",
                (student_id, listing_id, status, f"snapshot_{suffix}.pdf", age),
            )
            return int(cursor.lastrowid)

    def add_interview(self, application_id, age, state):
        with self.database.transaction() as connection:
            connection.execute(
                "INSERT INTO interview_slots(application_id, start_at, duration_minutes, mode, location_or_url, state) "
                "VALUES (?, strftime('%Y-%m-%dT%H:%M:%fZ','now',?), 60, 'Online', "
                "'https://meet.example.test/interview', ?)",
                (application_id, age, state),
            )

    def test_default_page_shows_counts_for_the_last_thirty_days(self):
        dashboard = self.login("admin@example.test")
        self.assertIn(b'href="/admin/statistics"', dashboard.data)

        page = self.client.get("/admin/statistics")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"<td>Student</td><td>2</td>", page.data)
        self.assertIn(b"<td>Recruiter</td><td>1</td>", page.data)
        self.assertIn(b"<td>Administrator</td><td>1</td>", page.data)
        self.assertIn(b"<td>Submitted</td><td>1</td>", page.data)
        self.assertIn(b"<td>Under Review</td><td>1</td>", page.data)
        self.assertIn(b"<td>Rejected</td><td>1</td>", page.data)
        self.assertIn(b"<td>Offer Made</td><td>0</td>", page.data)
        self.assertIn(b"<td>Active Intern</td><td>Example Company</td><td>2</td>", page.data)
        self.assertIn(b"<td>Second Active</td><td>Example Company</td><td>1</td>", page.data)
        self.assertNotIn(b"Expired Intern", page.data)
        self.assertIn(b"<strong>4</strong>Users created", page.data)
        self.assertIn(b"<strong>2</strong>Active listings (current)", page.data)
        self.assertIn(b"<strong>3</strong>Applications submitted", page.data)
        self.assertIn(b"<strong>2</strong>Scheduled interviews", page.data)

    def test_selected_date_range_filters_time_based_figures(self):
        yesterday = (datetime.now(CAIRO).date() - timedelta(days=1)).isoformat()
        self.login("admin@example.test")

        page = self.client.get(f"/admin/statistics?start={yesterday}&end={yesterday}")
        self.assertEqual(page.status_code, 200)
        self.assertIn(f"Selected range: {yesterday} to {yesterday}".encode(), page.data)
        self.assertIn(b"<td>Submitted</td><td>1</td>", page.data)
        self.assertIn(b"<td>Under Review</td><td>0</td>", page.data)
        self.assertIn(b"<td>Rejected</td><td>0</td>", page.data)
        self.assertIn(b"<strong>0</strong>Users created", page.data)
        self.assertIn(b"<strong>1</strong>Applications submitted", page.data)
        self.assertIn(b"<strong>2</strong>Active listings (current)", page.data)
        self.assertIn(b"<strong>2</strong>Scheduled interviews", page.data)
        self.assertIn(b"<td>Active Intern</td><td>Example Company</td><td>1</td>", page.data)
        self.assertNotIn(b"Second Active</td>", page.data)

    def test_invalid_ranges_return_a_field_explanation_without_figures(self):
        self.login("admin@example.test")
        for query, message in (
            ("start=2026-12-10&end=2026-12-01", b"start date must be on or before the end date"),
            ("start=2026-12-10", b"Choose both a start date and an end date"),
            ("start=not-a-date&end=2026-12-10", b"Enter valid dates as YYYY-MM-DD"),
        ):
            with self.subTest(query=query):
                page = self.client.get(f"/admin/statistics?{query}")
                self.assertEqual(page.status_code, 422)
                self.assertIn(message, page.data)
                self.assertNotIn(b"Users created", page.data)

        export = self.client.get("/admin/statistics/export.csv?start=2026-12-10&end=2026-12-01")
        self.assertEqual(export.status_code, 422)
        self.assertIn(b"start date must be on or before the end date", export.data)

    def test_csv_export_opens_with_the_same_figures(self):
        self.login("admin@example.test")
        response = self.client.get("/admin/statistics/export.csv")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.content_type.startswith("text/csv"))
        self.assertIn("attachment; filename=", response.headers["Content-Disposition"])
        self.assertIn("platform-statistics-", response.headers["Content-Disposition"])

        rows = list(csv.reader(io.StringIO(response.data.decode("utf-8"))))
        self.assertEqual(rows[0], ["Section", "Label", "Value"])
        self.assertIn(["Users by role", "Student", "2"], rows)
        self.assertIn(["Users by role", "Administrator", "1"], rows)
        self.assertIn(["Applications by status", "Submitted", "1"], rows)
        self.assertIn(["Applications by status", "Rejected", "1"], rows)
        self.assertIn(["Applications by status", "Withdrawn", "0"], rows)
        self.assertIn(["Applications per listing", "Active Intern (Example Company)", "2"], rows)
        self.assertIn(["Snapshot", "Active listings (current)", "2"], rows)
        self.assertIn(["Snapshot", "Scheduled interviews (current)", "2"], rows)

        yesterday = (datetime.now(CAIRO).date() - timedelta(days=1)).isoformat()
        filtered = self.client.get(f"/admin/statistics/export.csv?start={yesterday}&end={yesterday}")
        filtered_rows = list(csv.reader(io.StringIO(filtered.data.decode("utf-8"))))
        self.assertIn(["Range", "Start date (Cairo)", yesterday], filtered_rows)
        self.assertIn(["Applications by status", "Submitted", "1"], filtered_rows)
        self.assertIn(["Applications by status", "Under Review", "0"], filtered_rows)

    def test_statistics_routes_are_administrator_only(self):
        anonymous = self.app.test_client()
        self.assertEqual(anonymous.get("/admin/statistics").status_code, 403)
        self.assertEqual(anonymous.get("/admin/statistics/export.csv").status_code, 403)

        for email in ("student1@example.test", "recruiter@example.test"):
            with self.subTest(email=email):
                self.client = self.app.test_client()
                self.login(email)
                self.assertEqual(self.client.get("/admin/statistics").status_code, 403)
                self.assertEqual(self.client.get("/admin/statistics/export.csv").status_code, 403)
