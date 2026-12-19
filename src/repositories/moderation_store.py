def search_accounts(connection, query, role, state, limit):
    clauses, parameters = [], []
    if query.strip():
        clauses.append("(email LIKE ? COLLATE NOCASE OR full_name LIKE ? COLLATE NOCASE)")
        parameters += [f"%{query.strip()}%"] * 2
    if role:
        clauses.append("role = ?")
        parameters.append(role)
    if state:
        clauses.append("state = ?")
        parameters.append(state)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    return connection.execute(
        f"SELECT id, full_name, email, role, state, created_at FROM users {where} ORDER BY created_at DESC, id DESC LIMIT ?",
        (*parameters, limit),
    ).fetchall()


def search_listings(connection, query, visibility, limit):
    clauses, parameters = [], []
    if query.strip():
        clauses.append("(listings.title LIKE ? COLLATE NOCASE OR companies.name LIKE ? COLLATE NOCASE)")
        parameters += [f"%{query.strip()}%"] * 2
    if visibility == "visible":
        clauses.append("listings.removed = 0")
    elif visibility == "removed":
        clauses.append("listings.removed = 1")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    return connection.execute(
        f"""
        SELECT listings.id, listings.title, listings.state, listings.removed, listings.deadline,
               companies.name AS company_name,
               (SELECT COUNT(*) FROM applications WHERE applications.listing_id = listings.id) AS applicant_count
        FROM listings JOIN companies ON companies.id = listings.company_id
        {where}
        ORDER BY listings.created_at DESC, listings.id DESC
        LIMIT ?
        """,
        (*parameters, limit),
    ).fetchall()


def account(connection, user_id):
    return connection.execute("SELECT id, state FROM users WHERE id = ?", (user_id,)).fetchone()


def set_state(connection, user_id, state):
    connection.execute(
        "UPDATE users SET state = ?, session_version = session_version + 1 WHERE id = ?", (state, user_id)
    )


def listing(connection, listing_id):
    return connection.execute(
        """
        SELECT listings.id, listings.title, listings.removed, companies.recruiter_id
        FROM listings JOIN companies ON companies.id = listings.company_id
        WHERE listings.id = ?
        """,
        (listing_id,),
    ).fetchone()


def set_removed(connection, listing_id, removed):
    connection.execute("UPDATE listings SET removed = ? WHERE id = ?", (int(removed), listing_id))


def affected_students(connection, listing_id):
    return {
        row["student_id"] for row in connection.execute(
            "SELECT DISTINCT student_id FROM applications WHERE listing_id = ? AND status <> 'Withdrawn'",
            (listing_id,),
        )
    }
