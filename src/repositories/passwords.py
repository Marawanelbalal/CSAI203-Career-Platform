import sqlite3


class PasswordRepository:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def current_hash(self, account_id: int) -> str | None:
        row = self.connection.execute(
            "SELECT password_hash FROM users WHERE id = ? AND state = 'Active'", (account_id,)
        ).fetchone()
        return row["password_hash"] if row else None

    def replace_hash(self, account_id: int, old_hash: str, new_hash: str) -> bool:
        updated = self.connection.execute(
            """
            UPDATE users
            SET password_hash = ?, session_version = session_version + 1, failed_count = 0, locked_until = NULL
            WHERE id = ? AND password_hash = ? AND state = 'Active'
            """,
            (new_hash, account_id, old_hash),
        )
        return updated.rowcount == 1