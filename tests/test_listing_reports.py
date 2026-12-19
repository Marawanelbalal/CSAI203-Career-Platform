from tests.portal_case import PortalRouteCase


class ListingReportTests(PortalRouteCase):
    def setUp(self):
        super().setUp()
        recruiter = self.add_account("hr@example.test", "Recruiter")
        self.listing = self.create_listing(self.create_company(recruiter))
        self.url = f"/listings/{self.listing}"
        self.add_account("student@example.test", "Student")
        self.login("student@example.test")

    def test_duplicate_reports_are_reviewed_once_without_removing_listing(self):
        for _ in range(2):
            self.post(self.url + "/report", {"reason": "Unexpected fee"}, token_url=self.url)
        self.assertEqual(self.client.get("/admin/reports").status_code, 403)
        admin = self.add_account("admin@example.test", "Administrator")
        self.login("admin@example.test")
        queue = "/admin/reports"
        self.assertEqual(self.client.get(queue).data.count(b"Unexpected fee"), 1)
        self.post(queue + "/1/review", token_url=queue)
        self.assertIn(b"No pending listing reports", self.client.get(queue).data)
        with self.database.connection() as db:
            row = db.execute("SELECT state, reviewer_id, reviewed_at FROM listing_reports").fetchone()
            self.assertEqual((row["state"], row["reviewer_id"]), ("Reviewed", admin))
            self.assertIsNotNone(row["reviewed_at"])
        self.login("student@example.test")
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_invalid_or_closed_listing_reports_are_not_saved(self):
        self.assertEqual(self.client.post(self.url + "/report").status_code, 400)
        for reason in ("  ", "x" * 501):
            self.post(self.url + "/report", {"reason": reason}, token_url=self.url)
        with self.database.transaction() as db:
            db.execute("UPDATE listings SET state = 'Closed'")
        self.post(self.url + "/report", {"reason": "Unexpected fee"}, token_url="/listings")
        with self.database.connection() as db:
            self.assertIsNone(db.execute("SELECT id FROM listing_reports").fetchone())
