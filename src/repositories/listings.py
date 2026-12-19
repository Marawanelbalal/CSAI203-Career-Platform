"""Listing queries used by student search and recommendations."""

import re
from typing import Any

AMOUNT = r"([0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)"
MONTHLY_PAY = re.compile(
    rf"(?:EGP\s*)?{AMOUNT}(?:\s*(?:-|–|to)\s*{AMOUNT})?\s*(?:EGP)?\s*(?:per month|/\s*month|monthly)?",
    re.IGNORECASE,
)

def matches_pay(pay, minimum, maximum, category):
    pay = pay.strip().lower()
    if pay == 'paid':
        return category != 'Unpaid' and minimum is None and maximum is None
    if pay == 'unpaid':
        low = high = 0
    else:
        match = MONTHLY_PAY.fullmatch(pay)
        if not match:
            return False
        low = int(match[1].replace(',', ''))
        high = int((match[2] or match[1]).replace(',', ''))
    if category and category != ('Paid' if high else 'Unpaid'):
        return False
    return low <= high and (minimum is None or high >= minimum) and (maximum is None or low <= maximum)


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
                            ("mode", "l.mode")):
            value = (filters.get(key) or "").strip()
            if value:
                clauses.append(f"{column} = ? COLLATE NOCASE")
                params.append(value)
        pay = (filters.get('pay') or '').strip()
        category = pay.title() if pay.lower() in ('paid', 'unpaid') else ''
        if pay and not category:
            clauses.append('l.pay = ? COLLATE NOCASE')
            params.append(pay)
        if category or filters.get('min_pay') or filters.get('max_pay'):
            self.connection.create_function('matches_pay', 4, matches_pay, deterministic=True)
            clauses.append('matches_pay(l.pay, ?, ?, ?)')
            params.extend(int(filters[key]) if filters.get(key) else None for key in ('min_pay', 'max_pay'))
            params.append(category)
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
