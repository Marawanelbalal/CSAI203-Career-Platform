OWNED_APPLICATION = """
    SELECT applications.id, applications.status, applications.student_id, listings.title
    FROM applications
    JOIN listings ON listings.id = applications.listing_id
    JOIN companies ON companies.id = listings.company_id
    JOIN recruiters ON recruiters.user_id = companies.recruiter_id
    JOIN users ON users.id = recruiters.user_id
    WHERE applications.id = ? AND companies.recruiter_id = ? AND recruiters.approval = 'Approved' AND users.state = 'Active'
"""

OWNED_SLOT = """
    SELECT interview_slots.*, applications.status AS application_status, applications.student_id, listings.title
    FROM interview_slots
    JOIN applications ON applications.id = interview_slots.application_id
    JOIN listings ON listings.id = applications.listing_id
    JOIN companies ON companies.id = listings.company_id
    JOIN recruiters ON recruiters.user_id = companies.recruiter_id
    JOIN users ON users.id = recruiters.user_id
    WHERE interview_slots.id = ? AND companies.recruiter_id = ? AND recruiters.approval = 'Approved' AND users.state = 'Active'
"""



def conflict(connection, recruiter_id, student_id, values, ignore_slot_id, blocking_states):
    overlap = f"""
        SELECT 1 FROM interview_slots
        JOIN applications ON applications.id = interview_slots.application_id
        JOIN listings ON listings.id = applications.listing_id
        JOIN companies ON companies.id = listings.company_id
        WHERE interview_slots.id <> ? AND interview_slots.state IN ({', '.join('?' for _ in blocking_states)})
          AND datetime(interview_slots.start_at) < datetime(?)
          AND datetime(interview_slots.start_at, '+' || interview_slots.duration_minutes || ' minutes') > datetime(?)
    """
    window = (ignore_slot_id, *blocking_states, values["end_utc"], values["start_utc"])
    if connection.execute(overlap + " AND companies.recruiter_id = ? LIMIT 1", (*window, recruiter_id)).fetchone():
        return "recruiter"
    if connection.execute(overlap + " AND applications.student_id = ? LIMIT 1", (*window, student_id)).fetchone():
        return "student"
    return None


def owned_application(connection, application_id, recruiter_id):
    return connection.execute(OWNED_APPLICATION, (application_id, recruiter_id)).fetchone()


def schedule(connection, application_id, values):
    return connection.execute(
        "INSERT INTO interview_slots (application_id, start_at, duration_minutes, mode, location_or_url) VALUES (?, ?, ?, ?, ?)",
        (application_id, values["start_utc"], int(values["duration"]), values["mode"], values["location_or_url"]),
    ).lastrowid


def upcoming(connection, recruiter_id):
    return connection.execute(
        """
        SELECT interview_slots.*, applications.status AS application_status, listings.title, users.full_name
        FROM interview_slots
        JOIN applications ON applications.id = interview_slots.application_id
        JOIN users ON users.id = applications.student_id
        JOIN listings ON listings.id = applications.listing_id
        JOIN companies ON companies.id = listings.company_id
        WHERE companies.recruiter_id = ? AND interview_slots.state <> 'Canceled'
          AND datetime(interview_slots.start_at, '+' || interview_slots.duration_minutes || ' minutes') >= datetime('now')
        ORDER BY datetime(interview_slots.start_at), interview_slots.id
        """,
        (recruiter_id,),
    ).fetchall()


def owned_slot(connection, slot_id, recruiter_id):
    return connection.execute(OWNED_SLOT + " AND interview_slots.state <> 'Canceled'", (slot_id, recruiter_id)).fetchone()


def reschedule(connection, slot_id, values):
    connection.execute(
        """
        UPDATE interview_slots
        SET start_at = ?, duration_minutes = ?, mode = ?, location_or_url = ?, state = 'Proposed', response_comment = NULL,
            updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
        WHERE id = ?
        """,
        (values["start_utc"], int(values["duration"]), values["mode"], values["location_or_url"], slot_id),
    )


def cancel(connection, slot_id):
    connection.execute(
        "UPDATE interview_slots SET state = 'Canceled', updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') WHERE id = ?",
        (slot_id,),
    )
