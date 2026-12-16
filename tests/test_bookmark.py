"""FR-06 saved listings: Flask test-client coverage of save, list, and remove."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from tests.portal_case import PortalRouteCase


class SavedListingTests(PortalRouteCase):
    def setUp(self):
        super().setUp()
        recruiter_id = self.add_account("recruiter@example.test", "Recruiter")
        self.company_id = self.create_company(recruiter_id)
        self.listing_id = self.create_listing(self.company_id, title="Backend Intern")
        self.signup()

    def test_saved_listing_persists_across_sessions_and_can_be_removed(self):
        detail_url = f"/listings/{self.listing_id}"
        self.assertIn(b"Save listing", self.client.get(detail_url).data)

        saved = self.post(f"{detail_url}/save", token_url=detail_url, follow_redirects=True)
        self.assertIn(b"Listing saved", saved.data)
        self.assertIn(b"Remove from saved", self.client.get(detail_url).data)

        self.client = self.app.test_client()
        self.login("student@example.test")
        library = self.client.get("/saved-listings")
        self.assertEqual(library.status_code, 200)
        self.assertIn(b"Backend Intern", library.data)
        self.assertIn(b"Open", library.data)

        removed = self.post(
            f"/saved-listings/{self.listing_id}/remove", token_url="/saved-listings", follow_redirects=True
        )
        self.assertIn(b"removed from your saved listings", removed.data)
        self.assertIn(b"not saved any listings", removed.data)
        self.assertNotIn(b"Backend Intern", removed.data)

    def test_saving_twice_keeps_one_association(self):
        token_url = f"/listings/{self.listing_id}"
        token = self.csrf_token(token_url)
        for _ in range(2):
            response = self.client.post(f"{token_url}/save", data={"csrf_token": token})
            self.assertEqual(response.status_code, 303)
        with self.database.connection() as connection:
            count = connection.execute(
                "SELECT COUNT(*) FROM bookmarks WHERE listing_id = ?", (self.listing_id,)
            ).fetchone()[0]
        self.assertEqual(count, 1)
        library = self.client.get("/saved-listings")
        self.assertEqual(library.data.count(b"Backend Intern"), 1)

    def test_closed_or_expired_listings_cannot_be_saved(self):
        past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        for listing_id in (
            self.create_listing(self.company_id, title="Closed Role", state="Closed"),
            self.create_listing(self.company_id, title="Expired Role", deadline=past),
        ):
            with self.subTest(listing_id=listing_id):
                token = self.csrf_token("/saved-listings")
                response = self.client.post(
                    f"/listings/{listing_id}/save",
                    data={"csrf_token": token}, follow_redirects=True,
                )
                self.assertIn(b"cannot be saved", response.data)
                self.assertNotIn(b"Closed Role", self.client.get("/saved-listings").data)

    def test_saved_entries_show_unavailable_listings_without_a_link(self):
        token_url = f"/listings/{self.listing_id}"
        self.post(f"{token_url}/save", token_url=token_url)
        with self.database.transaction() as connection:
            connection.execute("UPDATE listings SET state = 'Closed' WHERE id = ?", (self.listing_id,))
        library = self.client.get("/saved-listings")
        self.assertIn(b"No longer open", library.data)
        self.assertNotIn(f'href="/listings/{self.listing_id}"'.encode(), library.data)

    def test_saved_routes_require_a_student_session_and_csrf(self):
        self.assertEqual(self.app.test_client().get("/saved-listings").status_code, 403)

        self.client = self.app.test_client()
        self.add_account("other@example.test", "Recruiter")
        self.login("other@example.test")
        token = self.csrf_token("/dashboard")
        self.assertEqual(
            self.client.post(f"/listings/{self.listing_id}/save", data={"csrf_token": token}).status_code, 403
        )

        self.client = self.app.test_client()
        self.login("student@example.test")
        self.assertEqual(self.client.post(f"/listings/{self.listing_id}/save").status_code, 400)
