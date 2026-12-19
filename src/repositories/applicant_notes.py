import sqlite3


class ApplicantNoteRepository:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def owns_application(self, recruiter_id: int, application_id: int) -> bool:
        return self.connection.execute(
            """
            SELECT 1 FROM applications
            JOIN listings ON listings.id = applications.listing_id
            JOIN companies ON companies.id = listings.company_id
            JOIN recruiters ON recruiters.user_id = companies.recruiter_id
            JOIN users ON users.id = recruiters.user_id
            WHERE applications.id = ? AND companies.recruiter_id = ?
              AND recruiters.approval = 'Approved' AND users.state = 'Active'
            """,
            (application_id, recruiter_id),
        ).fetchone() is not None

    def find(self, application_id: int):
        return self.connection.execute(
            "SELECT body, updated_at FROM applicant_notes WHERE application_id = ?", (application_id,)
        ).fetchone()

    def upsert(self, application_id: int, author_id: int, body: str) -> None:
        self.connection.execute(
            """
            INSERT INTO applicant_notes (application_id, author_id, body) VALUES (?, ?, ?)
            ON CONFLICT(application_id) DO UPDATE SET
                author_id = excluded.author_id, body = excluded.body,
                updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
            """,
            (application_id, author_id, body),
        )