from datetime import datetime, timedelta, timezone

from src.models.listing_search import ListingSearch, PAGE_SIZE
from src.models.recommendation import ranking_strategy
from tests.rabie_fixtures import RabieDatabaseCase


class RecommendationTests(RabieDatabaseCase):
    def test_skill_and_deadline_rank_the_same_eligible_listings(self):
        match = self.create_listing(title="Matching role", skills="Python, SQL")
        early = self.create_listing(title="Earlier role", skills="Design")
        closed = self.create_listing(title="Closed role", skills="Python, SQL")
        expired = self.create_listing(title="Expired role")
        removed = self.create_listing(title="Removed role")
        with self.database.transaction() as connection:
            connection.execute("UPDATE listings SET deadline = ? WHERE id = ?",
                               ((datetime.now(timezone.utc) + timedelta(days=1)).isoformat(), early))
            connection.execute("UPDATE listings SET state = 'Closed' WHERE id = ?", (closed,))
            connection.execute("UPDATE listings SET deadline = '2000-01-01T00:00:00Z' WHERE id = ?", (expired,))
            connection.execute("UPDATE listings SET removed = 1 WHERE id = ?", (removed,))
        skill = ListingSearch.search(ranking=ranking_strategy("skill", "python, SQL"))
        deadline = ListingSearch.search(ranking=ranking_strategy("deadline", "python, SQL"))
        skill_ids = [item["id"] for item in skill.items]
        deadline_ids = [item["id"] for item in deadline.items]
        self.assertEqual(skill_ids[0], match)
        self.assertEqual(deadline_ids[0], early)
        self.assertEqual(set(skill_ids), set(deadline_ids))
        self.assertTrue({closed, expired, removed}.isdisjoint(skill_ids))

    def test_ranking_precedes_pagination(self):
        for number in range(PAGE_SIZE + 1):
            self.create_listing(title=f"Other {number}", skills="Design")
        match = self.create_listing(title="Best match", skills="Python, SQL")
        page = ListingSearch.search(ranking=ranking_strategy("skill", "Python, SQL"))
        self.assertEqual(page.items[0]["id"], match)
