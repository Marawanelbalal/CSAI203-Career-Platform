import sqlite3


class AccountRepository:
    def __init__(self, connection: sqlite3.Connection):
        self._connection = connection

    def create(self, email: str, full_name: str, password_hash: str, role: str) -> int | None:
        account = self._connection.execute(
            """
            INSERT INTO users (email, full_name, password_hash, role)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(email) DO NOTHING
            RETURNING id
            """,
            (email, full_name, password_hash, role),
        ).fetchone()
        return account["id"] if account is not None else None

    def create_student_profile(self, account_id: int) -> None:
        self._connection.execute("INSERT INTO students (user_id) VALUES (?)", (account_id,))

    def create_recruiter_profile(self, account_id: int) -> None:
        self._connection.execute("INSERT INTO recruiters (user_id) VALUES (?)", (account_id,))
