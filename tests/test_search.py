from __future__ import annotations

import unittest

from src.models.listing_search import ListingSearch, PAGE_SIZE
from tests.rabie_fixtures import RabieDatabaseCase


class ListingSearchTests(RabieDatabaseCase):
    def test_monthly_pay_matches_overlapping_ranges_before_pagination(self):
        for i in range(11):
            self.create_listing(title=f"Engineer {i}", pay="8,000–12,000 EGP per month")
        self.create_listing(title="Volunteer", pay="Unpaid")
        self.create_listing(title="Hourly", pay="12000 EGP/hour")
        self.create_listing(title="Analyst", pay="EGP 14000")
        page = ListingSearch.search(filters={"min_pay": "12000", "max_pay": "13000"}, page=2)
        self.assertEqual((page.total, len(page.items)), (11, 1))
        self.assertEqual(ListingSearch.search(filters={"max_pay": "0"}).total, 1)
        self.assertEqual(ListingSearch.search(filters={"min_pay": "12001"}).total, 1)

    def test_keyword_matches_title_company_or_skill_and_combines_filters(self):
        self.create_listing(title="Backend Engineer", skills="Python, Flask", location="Giza", mode="Remote")
        self.create_listing(title="Data Intern", skills="SQL", location="Cairo", kind="Internship", mode="Hybrid")

        result = ListingSearch.search("python", {"kind": "Internship", "location": "Cairo", "mode": "Hybrid"})
        self.assertEqual(result.total, 1)
        self.assertEqual(result.items[0]["title"], "Python Intern")
        company_result = ListingSearch.search("example company")
        self.assertGreaterEqual(company_result.total, 1)

    def test_pagination_sorting_and_empty_state_counts(self):
        for number in range(1, PAGE_SIZE + 3):
            self.create_listing(title=f"Listing {number:02d}")
        first = ListingSearch.search(page=1)
        second = ListingSearch.search(page=2, sort="deadline")
        self.assertEqual((first.total, len(first.items), first.pages), (PAGE_SIZE + 3, PAGE_SIZE, 2))
        self.assertEqual((second.page, len(second.items)), (2, 3))
        empty = ListingSearch.search(filters={"field": "No Such Field"})
        self.assertEqual((empty.total, empty.items, empty.pages), (0, [], 0))

    def test_closed_expired_and_removed_listings_are_excluded(self):
        closed = self.create_listing(title="Closed role")
        removed = self.create_listing(title="Removed role")
        expired = self.create_listing(title="Expired role")
        with self.database.transaction() as connection:
            connection.execute("UPDATE listings SET state = 'Closed' WHERE id = ?", (closed,))
            connection.execute("UPDATE listings SET removed = 1 WHERE id = ?", (removed,))
            connection.execute("UPDATE listings SET deadline = '2000-01-01T00:00:00.000Z' WHERE id = ?", (expired,))
        titles = [item["title"] for item in ListingSearch.search().items]
        self.assertNotIn("Closed role", titles)
        self.assertNotIn("Removed role", titles)
        self.assertNotIn("Expired role", titles)


if __name__ == "__main__":
    unittest.main()
