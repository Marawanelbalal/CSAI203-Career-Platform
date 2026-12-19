"""Listing queries used by student search and recommendations."""

from typing import Any


class ListingRepository:
    def __init__(self, connection):
        self.connection = connection

    def search(self, query: str, filters: dict[str, str], sort: str, limit: int | None = None,
               offset: int = 0) -> tuple[int, list]:
        clauses = ["l.state = 'Open'", "l.removed = 0", "datetime(l.deadline) >= datetime('now')"]
        params: list[Any] = []
        keyword = (query or "").strip()
        if keyword:
            like = f"%{keyword}%"
            clauses.append("(l.title LIKE ? COLLATE NOCASE OR c.name LIKE ? COLLATE NOCASE OR l.skills LIKE ? COLLATE NOCASE)")
            params.extend((like, like, like))
        for key, column in (("kind", "l.kind"), ("location", "l.location"), ("field", "l.field"),
                            ("mode", "l.mode"), ("pay", "l.pay")):
            value = (filters.get(key) or "").strip()
            if value:
                clauses.append(f"{column} = ? COLLATE NOCASE")
                params.append(value)
        deadline = (filters.get("deadline") or "").strip()
        if deadline:
            clauses.append("date(l.deadline) <= date(?)")
            params.append(deadline)
        where = " AND ".join(clauses)
        order = "datetime(l.deadline) ASC, l.id DESC" if sort == "deadline" else "datetime(l.created_at) DESC, l.id DESC"
        source = "FROM listings l JOIN companies c ON c.id = l.company_id"
        total = self.connection.execute(f"SELECT COUNT(*) {source} WHERE {where}", params).fetchone()[0]
        sql = f"SELECT l.*, c.name AS company_name {source} WHERE {where} ORDER BY {order}"
        if limit is not None:
            sql += " LIMIT ? OFFSET ?"
            params.extend((limit, offset))
        return total, self.connection.execute(sql, params).fetchall()

    def open_listing(self, listing_id: int) -> dict | None:
        row = self.connection.execute(
            "SELECT l.*, c.name AS company_name FROM listings l JOIN companies c ON c.id = l.company_id "
            "WHERE l.id = ? AND l.state = 'Open' AND l.removed = 0 AND datetime(l.deadline) >= datetime('now')",
            (listing_id,),
        ).fetchone()
        if row is None:
            return None
        listing = dict(row)
        listing["questions"] = [dict(question) for question in self.connection.execute(
            "SELECT position, prompt FROM questions WHERE listing_id = ? ORDER BY position", (listing_id,)
        ).fetchall()]
        return listing
