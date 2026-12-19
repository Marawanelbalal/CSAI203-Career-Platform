OWNED_LISTING = """
    SELECT listings.*, (SELECT COUNT(*) FROM applications WHERE applications.listing_id = listings.id) AS applicant_count
    FROM listings
    JOIN companies ON companies.id = listings.company_id
    JOIN recruiters ON recruiters.user_id = companies.recruiter_id
    JOIN users ON users.id = recruiters.user_id
    WHERE companies.recruiter_id = ? AND recruiters.approval = 'Approved' AND users.state = 'Active'
"""



def approved_company(connection, recruiter_id):
    return connection.execute(
        """
        SELECT companies.id FROM companies
        JOIN recruiters ON recruiters.user_id = companies.recruiter_id
        JOIN users ON users.id = recruiters.user_id
        WHERE companies.recruiter_id = ? AND recruiters.approval = 'Approved' AND users.state = 'Active'
        """,
        (recruiter_id,),
    ).fetchone()


def insert(connection, company_id, values):
    return connection.execute(
        """
        INSERT INTO listings (
            company_id, title, kind, description, requirements, skills, field, location, mode, pay, openings, deadline
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            company_id, values["title"], values["kind"], values["description"], values["requirements"],
            values["skills"], values["field"], values["location"], values["mode"], values["pay"],
            int(values["openings"]), values["deadline_utc"],
        ),
    ).lastrowid


def owned_listings(connection, recruiter_id):
    return connection.execute(OWNED_LISTING + " ORDER BY listings.created_at DESC, listings.id DESC", (recruiter_id,)).fetchall()


def editable(connection, recruiter_id, listing_id):
    return connection.execute(OWNED_LISTING + " AND listings.id = ? AND listings.removed = 0", (recruiter_id, listing_id)).fetchone()


def prompts(connection, listing_id):
    return [
        question["prompt"] for question in connection.execute(
            "SELECT prompt FROM questions WHERE listing_id = ? ORDER BY position", (listing_id,)
        )
    ]


def update(connection, listing_id, values):
    connection.execute(
        """
        UPDATE listings SET title = ?, kind = ?, description = ?, requirements = ?, skills = ?, field = ?,
            location = ?, mode = ?, pay = ?, openings = ?, deadline = ?
        WHERE id = ?
        """,
        (
            values["title"], values["kind"], values["description"], values["requirements"], values["skills"],
            values["field"], values["location"], values["mode"], values["pay"], int(values["openings"]),
            values["deadline_utc"], listing_id,
        ),
    )
    connection.execute("DELETE FROM questions WHERE listing_id = ?", (listing_id,))


def change_state(connection, listing_id, state):
    connection.execute("UPDATE listings SET state = ? WHERE id = ?", (state, listing_id))


def owned(connection, recruiter_id, listing_id):
    return connection.execute(OWNED_LISTING + " AND listings.id = ?", (recruiter_id, listing_id)).fetchone()


def delete(connection, listing_id):
    connection.execute("DELETE FROM listings WHERE id = ?", (listing_id,))


def save_questions(connection, listing_id, prompts):
    connection.executemany(
        "INSERT INTO questions (listing_id, position, prompt) VALUES (?, ?, ?)",
        [(listing_id, position, prompt) for position, prompt in enumerate(prompts)],
    )
