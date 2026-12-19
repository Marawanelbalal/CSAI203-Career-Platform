from sqlite3 import Connection


class ListingReportRepository:
    def __init__(self, connection: Connection):
        self.connection = connection

    def submit(self, student_id, listing_id, reason):
        listing = self.connection.execute(
            "SELECT title FROM listings WHERE id = ? AND state = 'Open' AND removed = 0 "
            "AND datetime(deadline) >= datetime('now')", (listing_id,)
        ).fetchone()
        if listing is None:
            return None
        inserted = self.connection.execute(
            "INSERT INTO listing_reports(student_id, listing_id, listing_title, reason) "
            "VALUES (?, ?, ?, ?) ON CONFLICT(student_id, listing_id) WHERE state = 'Pending' DO NOTHING",
            (student_id, listing_id, listing["title"], reason),
        )
        if inserted.rowcount:
            return inserted.lastrowid
        return self.connection.execute(
            "SELECT id FROM listing_reports WHERE student_id = ? AND listing_id = ? AND state = 'Pending'",
            (student_id, listing_id),
        ).fetchone()["id"]

    def pending(self):
        return self.connection.execute(
            "SELECT r.id, r.listing_id, r.listing_title, r.reason, r.created_at, l.title, l.description, c.name "
            "FROM listing_reports r LEFT JOIN listings l ON l.id = r.listing_id "
            "LEFT JOIN companies c ON c.id = l.company_id "
            "WHERE r.state = 'Pending' ORDER BY r.created_at, r.id"
        ).fetchall()

    def review(self, report_id, admin_id):
        return self.connection.execute(
            "UPDATE listing_reports SET state = 'Reviewed', reviewer_id = ?, "
            "reviewed_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ? AND state = 'Pending'",
            (admin_id, report_id),
        ).rowcount == 1
