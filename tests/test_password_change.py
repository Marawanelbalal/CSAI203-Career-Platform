import re

from tests.portal_case import PortalRouteCase

NEW_PASSWORD = "Fresh2026pass"


class ChangePasswordRouteTests(PortalRouteCase):
    def setUp(self):
        super().setUp()
        self.add_account("student@example.test", "Student")
        self.add_account("admin@example.test", "Administrator")

    def change(self, old, new):
        return self.post("/account/password", {"old_password": old, "new_password": new}, token_url="/account/password")

    def can_log_in(self, email, password):
        client = self.app.test_client()
        token = re.search(rb'name="csrf_token" value="([^"]+)"', client.get("/login").data).group(1).decode()
        client.post("/login", data={"email": email, "password": password, "csrf_token": token})
        return client.get("/dashboard").status_code == 200

    def test_wrong_old_weak_or_unchanged_password_leaves_the_credential_unchanged(self):
        self.login("student@example.test")
        for old, new, field in (
            ("Wrong1234", NEW_PASSWORD, b"Your old password is not correct."),
            (self.password, "short", b"at least eight characters"),
            (self.password, "lettersonly", b"at least eight characters"),
            (self.password, self.password, b"different from your old one"),
        ):
            with self.subTest(new=new):
                response = self.change(old, new)
                self.assertEqual(response.status_code, 422)
                self.assertIn(field, response.data)
                self.assertNotIn(new.encode(), response.data)
        self.assertTrue(self.can_log_in("student@example.test", self.password))

    def test_success_ends_sessions_and_only_the_new_password_works(self):
        self.login("admin@example.test")
        other_device = self.app.test_client()
        token = re.search(rb'name="csrf_token" value="([^"]+)"', other_device.get("/login").data).group(1).decode()
        other_device.post("/login", data={"email": "admin@example.test", "password": self.password, "csrf_token": token})
        self.assertEqual(other_device.get("/dashboard").status_code, 200)

        response = self.change(self.password, NEW_PASSWORD)
        self.assertEqual((response.status_code, response.headers["Location"]), (303, "/login"))
        self.assertIn(b"Password changed", self.client.get("/login").data)
        self.assertEqual(self.client.get("/dashboard").status_code, 403)
        self.assertEqual(other_device.get("/dashboard").status_code, 403)
        self.assertFalse(self.can_log_in("admin@example.test", self.password))
        self.assertTrue(self.can_log_in("admin@example.test", NEW_PASSWORD))

    def test_signed_out_visitors_cannot_change_a_password(self):
        self.assertEqual(self.client.get("/account/password").status_code, 403)