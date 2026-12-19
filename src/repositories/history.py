class HistoryRepository:
    def __init__(self, connection):
        self.connection = connection

    def for_student(self, student_id):
        return self.connection.execute(
            "SELECT h.application_id, a.listing_id, h.status, h.occurred_at, h.comment "
            "FROM status_history h JOIN applications a ON a.id = h.application_id "
            "WHERE a.student_id = ? ORDER BY h.occurred_at, h.id", (student_id,)
        )

    def record(self, application_id, actor_id, status, comment):
        cursor = self.connection.execute(
            "INSERT INTO status_history(application_id, actor_id, status, comment, occurred_at) "
            "VALUES (?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
            (application_id, actor_id, status, comment),
        )
        return int(cursor.lastrowid)

    def entries(self, student_id, application_id):
        owned = self.connection.execute(
            "SELECT 1 FROM applications WHERE id = ? AND student_id = ?",
            (application_id, student_id),
        ).fetchone()
        if owned is None:
            return None
        return self.connection.execute(
            "SELECT h.id, h.application_id, h.actor_id, h.status, h.comment, h.occurred_at, "
            "u.full_name AS actor_name FROM status_history h JOIN users u ON u.id = h.actor_id "
            "WHERE h.application_id = ? ORDER BY h.occurred_at, h.id",
            (application_id,),
        ).fetchall()
