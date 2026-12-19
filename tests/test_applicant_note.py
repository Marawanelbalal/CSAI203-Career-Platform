from src.models import applicant_note
from tests.test_applicant_review import ApplicantFixture


class ApplicantNoteTests(ApplicantFixture):
    def save(self, text):
        url = f"/recruiter/applications/{self.application_id}"
        return self.post(f"{url}/note", {"note": text}, token_url=url)

    def stored_note(self):
        with self.database.connection() as connection:
            row = connection.execute("SELECT body, author_id FROM applicant_notes WHERE application_id = ?", (self.application_id,)).fetchone()
        return tuple(row) if row else None

    def test_note_persists_after_reload_and_can_be_revised(self):
        self.login("owner@example.test")
        self.assertEqual(self.save("  Strong SQL answers.  ").status_code, 303)
        self.assertIn(b"Strong SQL answers.", self.client.get(f"/recruiter/applications/{self.application_id}").data)
        self.save("Invite to the second round.")
        self.assertEqual(self.stored_note(), ("Invite to the second round.", self.owner_id))

    def test_invalid_note_is_refused_and_the_previous_note_is_kept(self):
        self.login("owner@example.test")
        self.save("First impression: good.")
        for text in ("   ", "x" * 2001):
            with self.subTest(length=len(text)):
                self.assertEqual(self.save(text).status_code, 422)
                self.assertEqual(self.stored_note()[0], "First impression: good.")

    def test_only_the_listing_owner_can_read_or_write_the_note(self):
        self.login("owner@example.test")
        self.save("Confidential assessment.")
        self.client.post("/logout", data={"csrf_token": self.csrf_token("/dashboard")})

        self.login("other@example.test")
        self.assertEqual(self.client.get(f"/recruiter/applications/{self.application_id}").status_code, 403)
        self.assertEqual(self.client.post(
            f"/recruiter/applications/{self.application_id}/note",
            data={"note": "Overwrite", "csrf_token": self.csrf_token("/dashboard")},
        ).status_code, 404)
        self.assertIsNone(applicant_note.get(self.database, self.other_id, self.application_id))
        self.assertEqual(self.stored_note()[0], "Confidential assessment.")
        self.client.post("/logout", data={"csrf_token": self.csrf_token("/dashboard")})

        self.login("student@example.test")
        for url in ("/applications", f"/applications/{self.application_id}/history", "/applications/history.csv", "/notifications"):
            with self.subTest(url=url):
                self.assertNotIn(b"Confidential assessment.", self.client.get(url).data)