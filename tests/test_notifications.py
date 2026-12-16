"""FR-11 in-app notifications: inbox window, unread count, read state, and deduplication."""

from __future__ import annotations

from src.services.notification_service import NotificationService
from tests.portal_case import PortalRouteCase


class NotificationTests(PortalRouteCase):
    def setUp(self):
        super().setUp()
        self.student_id = self.add_account("student@example.test", "Student")
        self.recruiter_id = self.add_account("recruiter@example.test", "Recruiter")

    def add_notification(self, recipient_id, event_key, message, age="-0 days", read_at=None):
        with self.database.transaction() as connection:
            cursor = connection.execute(
                "INSERT INTO notifications(recipient_id, event_key, message, created_at, read_at) "
                "VALUES (?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now',?), ?)",
                (recipient_id, event_key, message, age, read_at),
            )
            return int(cursor.lastrowid)

    def test_inbox_lists_recent_notifications_newest_first_and_badge_shows_unread(self):
        newest_id = self.add_notification(self.student_id, "e1", "Newest update")
        self.add_notification(self.student_id, "e2", "Older update", age="-2 days")
        self.add_notification(self.student_id, "e3", "Hidden expired update", age="-100 days")
        self.add_notification(self.recruiter_id, "e4", "Someone else's update")

        dashboard = self.login("student@example.test")
        self.assertIn(b'aria-label="2 unread"', dashboard.data)

        page = self.client.get("/notifications")
        self.assertEqual(page.status_code, 200)
        self.assertIn("2 unread".encode(), page.data)
        self.assertLess(page.data.index(b"Newest update"), page.data.index(b"Older update"))
        self.assertNotIn(b"Hidden expired update", page.data)
        self.assertNotIn(b"Someone else's update", page.data)
        self.assertIn(f'/notifications/{newest_id}/read'.encode(), page.data)

    def test_marking_one_then_all_as_read_updates_the_unread_count(self):
        first_id = self.add_notification(self.student_id, "e1", "First update", age="-1 hours")
        self.add_notification(self.student_id, "e2", "Second update", age="-2 hours")
        self.login("student@example.test")

        read_one = self.post(
            f"/notifications/{first_id}/read", token_url="/notifications", follow_redirects=True
        )
        self.assertIn(b"1 unread", read_one.data)
        self.assertIn(b"Read", read_one.data)
        self.assertIn(b'aria-label="1 unread"', self.client.get("/dashboard").data)

        read_all = self.post("/notifications/read-all", token_url="/notifications", follow_redirects=True)
        self.assertIn(b"Marked 1 notification as read.", read_all.data)
        self.assertIn(b"0 unread", read_all.data)
        self.assertNotIn(b"Mark as read", read_all.data)
        self.assertNotIn(b"unread", self.client.get("/dashboard").data.split(b"Notifications")[1].split(b"</a>")[0])
        self.assertNotIn(b'aria-label="1 unread"', self.client.get("/dashboard").data)

        again = self.post("/notifications/read-all", token_url="/notifications", follow_redirects=True)
        self.assertIn(b"Marked 0 notifications as read.", again.data)

    def test_recipient_cannot_mark_another_users_notification(self):
        own_id = self.add_notification(self.student_id, "e1", "Own update")
        other_id = self.add_notification(self.recruiter_id, "e2", "Recruiter update")
        self.login("student@example.test")

        denied = self.post(
            f"/notifications/{other_id}/read", token_url="/notifications", follow_redirects=True
        )
        self.assertIn(b"not in your inbox", denied.data)
        with self.database.connection() as connection:
            row = connection.execute(
                "SELECT read_at FROM notifications WHERE id = ?", (other_id,)
            ).fetchone()
            own = connection.execute(
                "SELECT read_at FROM notifications WHERE id = ?", (own_id,)
            ).fetchone()
        self.assertIsNone(row["read_at"])
        self.assertIsNone(own["read_at"])
        self.assertIn(b"1 unread", denied.data)

    def test_inbox_requires_a_session_and_read_actions_require_csrf(self):
        anonymous = self.app.test_client()
        self.assertEqual(anonymous.get("/notifications").status_code, 403)
        self.assertEqual(anonymous.post("/notifications/read-all").status_code, 403)
        self.login("student@example.test")
        self.assertEqual(self.client.post("/notifications/read-all").status_code, 400)

    def test_shared_service_keeps_one_notification_per_event_and_recipient(self):
        with self.app.app_context():
            with self.database.transaction() as connection:
                for _ in range(3):
                    NotificationService.notify(connection, self.student_id, "application:1:submitted", "Applied.")
                NotificationService.notify(connection, self.recruiter_id, "application:1:submitted", "Applied.")
        with self.database.connection() as connection:
            counts = connection.execute(
                "SELECT recipient_id, COUNT(*) AS total FROM notifications GROUP BY recipient_id ORDER BY recipient_id"
            ).fetchall()
        self.assertEqual([(row["recipient_id"], row["total"]) for row in counts],
                         [(self.student_id, 1), (self.recruiter_id, 1)])

    def test_recruiter_approval_notifies_the_recruiter_once(self):
        admin_id = self.add_account("admin@example.test", "Administrator")
        with self.database.transaction() as connection:
            connection.execute(
                "INSERT INTO companies(recruiter_id, name) VALUES (?, 'Pending Co')", (self.recruiter_id,)
            )
        self.login("admin@example.test")
        token = self.csrf_token(f"/admin/recruiters/{self.recruiter_id}")

        decided = self.client.post(
            f"/admin/recruiters/{self.recruiter_id}",
            data={"csrf_token": token, "decision": "Approved", "reason": ""},
            follow_redirects=True,
        )
        self.assertEqual(decided.status_code, 200)
        self.client.post(
            f"/admin/recruiters/{self.recruiter_id}",
            data={"csrf_token": token, "decision": "Rejected", "reason": "Second decision"},
            follow_redirects=True,
        )

        with self.database.connection() as connection:
            rows = connection.execute(
                "SELECT recipient_id, event_key, message FROM notifications WHERE recipient_id = ?",
                (self.recruiter_id,),
            ).fetchall()
            actor = connection.execute("SELECT id FROM users WHERE email = 'admin@example.test'").fetchone()
        self.assertEqual(actor["id"], admin_id)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["event_key"], f"recruiter:{self.recruiter_id}:decision")
        self.assertIn("approved", rows[0]["message"])

        self.client = self.app.test_client()
        self.login("recruiter@example.test")
        inbox = self.client.get("/notifications")
        self.assertIn(b"recruiter account was approved", inbox.data)
