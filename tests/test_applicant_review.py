from pathlib import Path

from src.services.file_store import FileStore
from tests.portal_case import PortalRouteCase

SNAPSHOT_KEY = "snapshot_" + "a" * 32 + ".pdf"
SNAPSHOT_BYTES = b"%PDF-1.4 submitted resume"


class ApplicantFixture(PortalRouteCase):
    def setUp(self):
        super().setUp()
        self.app.instance_path = str(Path(self.database.path).parent / "instance")
        self.owner_id = self.add_account("owner@example.test", "Recruiter")
        self.other_id = self.add_account("other@example.test", "Recruiter")
        self.student_id = self.add_account("student@example.test", "Student", full_name="Mona Hassan")
        with self.database.transaction() as connection:
            connection.execute("UPDATE recruiters SET approval = 'Approved'")
            connection.execute("UPDATE students SET skills = 'Python, SQL', university = 'Zewail City' WHERE user_id = ?", (self.student_id,))
        self.listing_id = self.create_listing(self.create_company(self.owner_id))
        self.create_company(self.other_id, "Other Company")
        with self.database.transaction() as connection:
            self.application_id = connection.execute(
                """
                INSERT INTO applications (student_id, listing_id, snapshot_key, snapshot_name, snapshot_mime, cover_note)
                VALUES (?, ?, ?, 'mona-cv.pdf', 'application/pdf', 'I enjoy building APIs.')
                """,
                (self.student_id, self.listing_id, SNAPSHOT_KEY),
            ).lastrowid
            connection.execute(
                "INSERT INTO answers (application_id, position, prompt, answer) VALUES (?, 0, 'Why us?', 'Great mentors')",
                (self.application_id,),
            )
        with self.app.app_context():
            path = FileStore._path(SNAPSHOT_KEY)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(SNAPSHOT_BYTES)


class ApplicantReviewRouteTests(ApplicantFixture):
    def test_owner_sees_and_filters_applicants(self):
        self.login("owner@example.test")
        page = self.client.get(f"/recruiter/listings/{self.listing_id}/applicants")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"Mona Hassan", page.data)
        self.assertIn(b"Mona Hassan", self.client.get(f"/recruiter/listings/{self.listing_id}/applicants?q=sql").data)
        self.assertNotIn(b"Mona Hassan", self.client.get(f"/recruiter/listings/{self.listing_id}/applicants?q=java").data)
        self.assertNotIn(b"Mona Hassan", self.client.get(f"/recruiter/listings/{self.listing_id}/applicants?status=Rejected").data)

    def test_dossier_shows_cover_note_and_answers_and_snapshot_matches(self):
        self.login("owner@example.test")
        dossier = self.client.get(f"/recruiter/applications/{self.application_id}")
        self.assertEqual(dossier.status_code, 200)
        for text in (b"I enjoy building APIs.", b"Why us?", b"Great mentors", b"Zewail City"):
            self.assertIn(text, dossier.data)
        download = self.client.get(f"/recruiter/applications/{self.application_id}/resume")
        self.assertEqual(download.status_code, 200)
        self.assertEqual(download.data, SNAPSHOT_BYTES)
        self.assertIn("mona-cv.pdf", download.headers["Content-Disposition"])
        download.close()

    def test_other_recruiters_and_students_get_403(self):
        self.login("other@example.test")
        for url in (
            f"/recruiter/listings/{self.listing_id}/applicants",
            f"/recruiter/applications/{self.application_id}",
            f"/recruiter/applications/{self.application_id}/resume",
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)
        self.client.post("/logout", data={"csrf_token": self.csrf_token("/dashboard")})
        self.login("student@example.test")
        self.assertEqual(self.client.get(f"/recruiter/applications/{self.application_id}").status_code, 403)