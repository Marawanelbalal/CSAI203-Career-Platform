from __future__ import annotations

import sqlite3
import sqlite3
import unittest
from dataclasses import FrozenInstanceError

from src.models.application import Application, ApplicationError
from tests.rabie_fixtures import RabieDatabaseCase


class StatusHistoryTests(RabieDatabaseCase):
    def test_each_status_change_appends_one_chronological_entry(self):
        application_id = Application.submit(1, self.listing_id, self.resume_id)
        Application.change_status(2, application_id, "Shortlisted", "Strong profile")
        Application.change_status(2, application_id, "Rejected", "Position filled")

        history = Application.history(1, application_id)
        self.assertEqual([entry.status for entry in history], ["Submitted", "Shortlisted", "Rejected"])
        self.assertEqual(history[-1].comment, "Position filled")
        self.assertTrue(all(entry.actor_name for entry in history))
        with self.assertRaises(FrozenInstanceError):
            history[0].status = "Rejected"
        with self.database.connection() as connection:
            with self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
                connection.execute("UPDATE status_history SET comment = 'edited' WHERE application_id = ?", (history[0].application_id,))
            with self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
                connection.execute("DELETE FROM status_history WHERE application_id = ?", (history[0].application_id,))

    def test_status_and_history_roll_back_together_if_history_insert_fails(self):
        application_id = Application.submit(1, self.listing_id, self.resume_id)
        with self.database.transaction() as connection:
            connection.execute(
                "CREATE TRIGGER fail_history_insert BEFORE INSERT ON status_history "
                "WHEN NEW.status = 'Shortlisted' BEGIN SELECT RAISE(ABORT, 'history unavailable'); END"
            )
        with self.assertRaisesRegex(sqlite3.IntegrityError, "history unavailable"):
            Application.change_status(2, application_id, "Shortlisted")
        with self.database.connection() as connection:
            current = connection.execute("SELECT status FROM applications WHERE id = ?", (application_id,)).fetchone()[0]
            count = connection.execute("SELECT COUNT(*) FROM status_history WHERE application_id = ?", (application_id,)).fetchone()[0]
        self.assertEqual(current, "Submitted")
        self.assertEqual(count, 1)

    def test_rejection_requires_comment_and_student_cannot_set_recruiter_status(self):
        application_id = Application.submit(1, self.listing_id, self.resume_id)
        with self.assertRaisesRegex(ApplicationError, "comment is required"):
            Application.change_status(2, application_id, "Rejected")
        with self.assertRaisesRegex(ApplicationError, "Application not found"):
            Application.change_status(1, application_id, "Shortlisted")
        Application.change_status(2, application_id, "Rejected", "Role closed")
        self.assertEqual(Application.history(1, application_id)[-1].comment, "Role closed")


if __name__ == "__main__":
    unittest.main()
