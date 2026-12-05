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

    def create_company(self, recruiter_id: int, name: str) -> None:
        self._connection.execute("INSERT INTO companies (recruiter_id, name) VALUES (?, ?)", (recruiter_id, name))

    def find_for_login(self, email: str) -> sqlite3.Row | None:
        return self._connection.execute(
            "SELECT id, password_hash, state, failed_count, locked_until, session_version FROM users WHERE email = ?",
            (email,),
        ).fetchone()

    def find_session_user(self, account_id: int) -> sqlite3.Row | None:
        return self._connection.execute(
            """
            SELECT users.id, users.full_name, users.role, users.state, users.session_version,
                   recruiters.approval, recruiters.reason
            FROM users LEFT JOIN recruiters ON recruiters.user_id = users.id
            WHERE users.id = ?
            """,
            (account_id,),
        ).fetchone()

    def record_login_attempt(self, account_id: int, failed_count: int, locked_until: str | None) -> None:
        self._connection.execute(
            "UPDATE users SET failed_count = ?, locked_until = ? WHERE id = ?",
            (failed_count, locked_until, account_id),
        )

    def revoke_sessions(self, account_id: int, version: int) -> None:
        self._connection.execute(
            "UPDATE users SET session_version = session_version + 1 WHERE id = ? AND session_version = ?",
            (account_id, version),
        )
