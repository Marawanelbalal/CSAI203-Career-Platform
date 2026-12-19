import csv
from io import StringIO

from tests.portal_case import PortalRouteCase


class StudentHistoryTests(PortalRouteCase):
    def test_history_and_csv_are_private_and_chronological(self):
        student = self.add_account("one@example.test", "Student")
        self.add_account("two@example.test", "Student")
        recruiter = self.add_account("hr@example.test", "Recruiter")
        listing = self.create_listing(self.create_company(recruiter))
        with self.database.transaction() as db:
            application = db.execute(
                "INSERT INTO applications(student_id, listing_id, snapshot_key, snapshot_name, snapshot_mime) "
                "VALUES (?, ?, 'copy', 'cv.pdf', 'application/pdf')", (student, listing)
            ).lastrowid
            db.executemany(
                "INSERT INTO status_history(application_id, actor_id, status, comment, occurred_at) VALUES (?,?,?,?,?)",
                [(application, recruiter, "Shortlisted", "=1+1", "2026-12-02T10:00:00Z"),
                 (application, recruiter, "Under Review", "Hello, student", "2026-12-01T10:00:00Z")],
            )

        url = "/applications/history.csv"
        self.login("one@example.test")
        rows = list(csv.reader(StringIO(self.client.get(url).text)))
        self.assertEqual([(row[2], row[4]) for row in rows[1:]],
                         [("Under Review", "Hello, student"), ("Shortlisted", "'=1+1")])
        self.login("two@example.test")
        self.assertEqual(self.client.get(f"/applications/{application}/history").status_code, 404)
        self.assertEqual(self.client.get(url).text.splitlines(), [",".join(rows[0])])
        self.login("hr@example.test")
        self.assertEqual(self.client.get(url).status_code, 403)
