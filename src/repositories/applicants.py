SORTS = {
    "newest": "applications.submitted_at DESC, applications.id DESC",
    "oldest": "applications.submitted_at ASC, applications.id ASC",
    "name": "users.full_name COLLATE NOCASE ASC, applications.id ASC",
    "status": "applications.status ASC, applications.submitted_at DESC",
}


OWNED_LISTING = """
    SELECT listings.id, listings.title, listings.state, listings.removed
    FROM listings
    JOIN companies ON companies.id = listings.company_id
    JOIN recruiters ON recruiters.user_id = companies.recruiter_id
    JOIN users ON users.id = recruiters.user_id
    WHERE listings.id = ? AND companies.recruiter_id = ? AND recruiters.approval = 'Approved' AND users.state = 'Active'
"""

OWNED_APPLICATION = """
    FROM applications
    JOIN listings ON listings.id = applications.listing_id
    JOIN companies ON companies.id = listings.company_id
    JOIN recruiters ON recruiters.user_id = companies.recruiter_id
    JOIN users AS owners ON owners.id = recruiters.user_id
    JOIN users ON users.id = applications.student_id
    LEFT JOIN students ON students.user_id = applications.student_id
    WHERE applications.id = ? AND companies.recruiter_id = ?
      AND recruiters.approval = 'Approved' AND owners.state = 'Active'
"""



def for_listing(connection, listing_id, filters):
    clauses, parameters = ["applications.listing_id = ?"], [listing_id]
    if filters["status"]:
        clauses.append("applications.status = ?")
        parameters.append(filters["status"])
    if filters["since"]:
        clauses.append("date(applications.submitted_at) >= date(?)")
        parameters.append(filters["since"])
    if filters["q"]:
        clauses.append("(users.full_name LIKE ? COLLATE NOCASE OR students.skills LIKE ? COLLATE NOCASE)")
        parameters += [f"%{filters['q']}%"] * 2
    return connection.execute(
        f"""
        SELECT applications.id, applications.status, applications.submitted_at,
               users.full_name, users.email, students.university, students.major, students.skills
        FROM applications
        JOIN users ON users.id = applications.student_id
        LEFT JOIN students ON students.user_id = applications.student_id
        WHERE {' AND '.join(clauses)}
        ORDER BY {SORTS[filters['sort']]}
        """,
        parameters,
    ).fetchall()


def owned_listing(connection, listing_id, recruiter_id):
    return connection.execute(OWNED_LISTING, (listing_id, recruiter_id)).fetchone()


def dossier(connection, application_id, recruiter_id):
    return connection.execute(
        """
        SELECT applications.id, applications.status, applications.cover_note, applications.submitted_at,
               applications.snapshot_name, applications.listing_id, listings.title AS listing_title,
               users.full_name, users.email, students.university, students.major, students.graduation_year,
               students.phone, students.skills, students.bio, students.gpa
        """ + OWNED_APPLICATION,
        (application_id, recruiter_id),
    ).fetchone()


def answers(connection, application_id):
    return connection.execute(
        "SELECT prompt, answer FROM answers WHERE application_id = ? ORDER BY position", (application_id,)
    ).fetchall()


def history(connection, application_id):
    return connection.execute(
        """
        SELECT status_history.status, status_history.comment, status_history.occurred_at, users.full_name AS actor_name
        FROM status_history JOIN users ON users.id = status_history.actor_id
        WHERE status_history.application_id = ?
        ORDER BY status_history.occurred_at, status_history.id
        """,
        (application_id,),
    ).fetchall()


def snapshot(connection, application_id, recruiter_id):
    return connection.execute(
        "SELECT applications.snapshot_key, applications.snapshot_name, applications.snapshot_mime " + OWNED_APPLICATION,
        (application_id, recruiter_id),
    ).fetchone()


def for_status_change(connection, application_id, recruiter_id):
    return connection.execute(
        "SELECT applications.student_id, applications.listing_id, applications.status " + OWNED_APPLICATION,
        (application_id, recruiter_id),
    ).fetchone()


def set_status(connection, application_id, status):
    connection.execute(
        "UPDATE applications SET status = ? WHERE id = ?", (status, application_id)
    )
