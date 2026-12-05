from __future__ import annotations

import sqlite3
import unittest

from src.models.application import Application, ApplicationError
from src.services.file_store import FileStore
from tests.rabie_fixtures import RabieDatabaseCase


class ApplicationTests(RabieDatabaseCase):
    def test_submit_captures_resume_answers_history_and_recruiter_notification(self):
        self.add_screening_question(self.listing_id, "Why this role?")
        application_id = Application.submit(1, self.listing_id, self.resume_id, "I am interested.", ["I enjoy Python."])

        with self.database.connection() as connection:
            application = connection.execute("SELECT * FROM applications WHERE id = ?", (application_id,)).fetchone()
            history = connection.execute("SELECT status, actor_id FROM status_history WHERE application_id = ?", (application_id,)).fetchall()
            answer = connection.execute("SELECT prompt, answer FROM answers WHERE application_id = ?", (application_id,)).fetchone()
            notification = connection.execute("SELECT recipient_id, event_key FROM notifications").fetchall()
        self.assertEqual(application["status"], "Submitted")
        self.assertEqual([(row["status"], row["actor_id"]) for row in history], [("Submitted", 1)])
        self.assertEqual((answer["prompt"], answer["answer"]), ("Why this role?", "I enjoy Python."))
        self.assertEqual([(row["recipient_id"], row["event_key"]) for row in notification], [(2, f"application:{application_id}:submitted")])
        with FileStore.open(application["snapshot_key"]) as snapshot:
            self.assertEqual(snapshot.read(), self.resume_bytes)

    def test_incomplete_profile_closed_listing_and_bad_resume_create_no_application(self):
        with self.database.transaction() as connection:
            connection.execute("UPDATE students SET university = NULL WHERE user_id = 1")
        with self.assertRaisesRegex(ApplicationError, "Complete your name"):
            Application.submit(1, self.listing_id, self.resume_id)
        with self.database.transaction() as connection:
            connection.execute("UPDATE students SET university = 'Example University' WHERE user_id = 1")
            connection.execute("UPDATE listings SET state = 'Closed' WHERE id = ?", (self.listing_id,))
        with self.assertRaisesRegex(ApplicationError, "closed or past"):
            Application.submit(1, self.listing_id, self.resume_id)
        with self.database.connection() as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM applications").fetchone()[0], 0)

    def test_active_duplicate_is_rejected_but_withdrawn_application_can_be_replaced(self):
        first = Application.submit(1, self.listing_id, self.resume_id)
        with self.assertRaisesRegex(ApplicationError, "active application"):
            Application.submit(1, self.listing_id, self.resume_id)
        self.assertEqual(Application.for_student(1)[0]["id"], first)
        Application.withdraw(1, first)
        second = Application.submit(1, self.listing_id, self.resume_id)
        self.assertNotEqual(first, second)
        with self.database.connection() as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM applications").fetchone()[0], 2)

    def test_database_active_application_index_closes_concurrent_duplicate_race(self):
        first = Application.submit(1, self.listing_id, self.resume_id)
        with self.database.transaction() as connection:
            connection.execute("UPDATE applications SET status = 'Rejected' WHERE id = ?", (first,))
            connection.execute("INSERT INTO applications(student_id, listing_id, status, snapshot_key, snapshot_name, snapshot_mime) VALUES (1, ?, 'Submitted', 'snapshot_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.pdf', 'resume.pdf', 'application/pdf')", (self.listing_id,))
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute("INSERT INTO applications(student_id, listing_id, status, snapshot_key, snapshot_name, snapshot_mime) VALUES (1, ?, 'Submitted', 'snapshot_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb.pdf', 'resume.pdf', 'application/pdf')", (self.listing_id,))


if __name__ == "__main__":
    unittest.main()
