"""Persistence for student application, resume and interview workflows.

The caller owns the connection and transaction.
"""


class StudentWorkflowRepository:
    def __init__(self, connection):
        self.connection = connection

    def applications(self, student_id):
        return self.connection.execute(
            "SELECT a.*, l.title, c.name AS company_name FROM applications a "
            "JOIN listings l ON l.id = a.listing_id JOIN companies c ON c.id = l.company_id "
            "WHERE a.student_id = ? ORDER BY a.submitted_at DESC, a.id DESC", (student_id,)
        ).fetchall()

    def resumes(self, student_id):
        return self.connection.execute(
            "SELECT * FROM resumes WHERE student_id = ? ORDER BY is_default DESC, created_at DESC, id DESC",
            (student_id,),
        ).fetchall()

    def upcoming_interviews(self, student_id):
        return self.connection.execute(
            "SELECT i.*, a.id AS application_id, l.title, c.name AS company_name FROM interview_slots i "
            "JOIN applications a ON a.id = i.application_id JOIN listings l ON l.id = a.listing_id "
            "JOIN companies c ON c.id = l.company_id WHERE a.student_id = ? AND i.state <> 'Canceled' "
            "AND datetime(i.start_at) >= datetime('now') ORDER BY datetime(i.start_at)", (student_id,)
        ).fetchall()

    def profile_for_application(self, student_id):
        return self.connection.execute(
            "SELECT u.full_name, s.university, s.major, s.graduation_year "
            "FROM users u JOIN students s ON s.user_id = u.id WHERE u.id = ?", (student_id,)
        ).fetchone()

    def available_listing(self, listing_id):
        return self.connection.execute(
            "SELECT l.id, c.recruiter_id FROM listings l JOIN companies c ON c.id = l.company_id "
            "WHERE l.id = ? AND l.state = 'Open' AND l.removed = 0 AND datetime(l.deadline) >= datetime('now')",
            (listing_id,)
        ).fetchone()

    def resume(self, student_id, resume_id):
        return self.connection.execute(
            "SELECT * FROM resumes WHERE id = ? AND student_id = ?", (resume_id, student_id)
        ).fetchone()

    def questions(self, listing_id):
        return self.connection.execute(
            "SELECT position, prompt FROM questions WHERE listing_id = ? ORDER BY position", (listing_id,)
        ).fetchall()

    def active_application(self, student_id, listing_id, excluding=None):
        return self.connection.execute(
            "SELECT 1 FROM applications WHERE student_id = ? AND listing_id = ? "
            "AND status NOT IN ('Rejected','Withdrawn') AND (? IS NULL OR id <> ?) LIMIT 1",
            (student_id, listing_id, excluding, excluding)
        ).fetchone()

    def insert_application(self, student_id, listing_id, snapshot, name, mime, note):
        cursor = self.connection.execute(
            "INSERT INTO applications(student_id, listing_id, status, snapshot_key, snapshot_name, "
            "snapshot_mime, cover_note, submitted_at) "
            "VALUES (?, ?, 'Submitted', ?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
            (student_id, listing_id, snapshot, name, mime, note)
        )
        return int(cursor.lastrowid)

    def insert_answers(self, application_id, questions, answers):
        self.connection.executemany(
            "INSERT INTO answers(application_id, position, prompt, answer) VALUES (?, ?, ?, ?)",
            [(application_id, question["position"], question["prompt"], str(answer).strip())
             for question, answer in zip(questions, answers, strict=True)]
        )

    def withdrawal_details(self, student_id, application_id):
        return self.connection.execute(
            "SELECT a.status, a.listing_id, c.recruiter_id FROM applications a "
            "JOIN listings l ON l.id = a.listing_id JOIN companies c ON c.id = l.company_id "
            "WHERE a.id = ? AND a.student_id = ?", (application_id, student_id)
        ).fetchone()

    def withdraw(self, application_id):
        self.connection.execute("UPDATE applications SET status = 'Withdrawn' WHERE id = ?", (application_id,))

    def resume_count(self, student_id):
        return self.connection.execute("SELECT COUNT(*) FROM resumes WHERE student_id = ?", (student_id,)).fetchone()[0]

    def insert_resume(self, student_id, key, name, mime, size, is_default):
        cursor = self.connection.execute(
            "INSERT INTO resumes(student_id, storage_key, name, mime, size_bytes, is_default, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
            (student_id, key, name, mime, size, is_default)
        )
        return int(cursor.lastrowid)

    def set_default_resume(self, student_id, resume_id):
        self.connection.execute("UPDATE resumes SET is_default = 0 WHERE student_id = ?", (student_id,))
        self.connection.execute("UPDATE resumes SET is_default = 1 WHERE id = ?", (resume_id,))

    def delete_resume(self, student_id, resume_id, was_default):
        self.connection.execute("DELETE FROM resumes WHERE id = ?", (resume_id,))
        if was_default:
            replacement = self.connection.execute(
                "SELECT id FROM resumes WHERE student_id = ? ORDER BY created_at DESC, id DESC LIMIT 1", (student_id,)
            ).fetchone()
            if replacement:
                self.connection.execute("UPDATE resumes SET is_default = 1 WHERE id = ?", (replacement["id"],))

    def interview_response_details(self, student_id, interview_id):
        return self.connection.execute(
            "SELECT i.application_id, l.id AS listing_id, c.recruiter_id, i.state FROM interview_slots i "
            "JOIN applications a ON a.id = i.application_id JOIN listings l ON l.id = a.listing_id "
            "JOIN companies c ON c.id = l.company_id WHERE i.id = ? AND a.student_id = ?",
            (interview_id, student_id)
        ).fetchone()

    def record_interview_response(self, interview_id, response, note):
        self.connection.execute(
            "UPDATE interview_slots SET state = ?, response_comment = ?, updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?",
            (response, note, interview_id)
        )
