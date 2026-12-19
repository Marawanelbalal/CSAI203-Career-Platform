def company(connection, recruiter_id):
    return connection.execute(
        """
        SELECT companies.name, industry, size, location, website, description, contact_email
        FROM companies
        JOIN recruiters ON recruiters.user_id = companies.recruiter_id
        WHERE companies.recruiter_id = ? AND recruiters.approval <> 'Rejected'
        """,
        (recruiter_id,),
    ).fetchone()


def update_company(connection, recruiter_id, values):
    return connection.execute(
        """
        UPDATE companies
        SET name = ?, industry = ?, size = ?, location = ?, website = ?, description = ?, contact_email = ?
        WHERE recruiter_id = ? AND EXISTS (
            SELECT 1 FROM recruiters JOIN users ON users.id = recruiters.user_id
            WHERE recruiters.user_id = companies.recruiter_id
              AND recruiters.approval <> 'Rejected' AND users.state = 'Active'
        )
        """,
        (
            values["name"],
            values["industry"] or None,
            values["size"] or None,
            values["location"] or None,
            values["website"] or None,
            values["description"] or None,
            values["contact_email"] or None,
            recruiter_id,
        ),
    ).rowcount == 1


def pending(connection):
    return connection.execute(
        """
        SELECT users.id, users.full_name, users.email, users.created_at, companies.name AS company_name
        FROM recruiters
        JOIN users ON users.id = recruiters.user_id
        LEFT JOIN companies ON companies.recruiter_id = recruiters.user_id
        WHERE recruiters.approval = 'Pending' AND users.state = 'Active'
        ORDER BY users.created_at, users.id
        """
    ).fetchall()


def pending_details(connection, recruiter_id):
    return connection.execute(
        """
        SELECT users.id, users.full_name, users.email, users.created_at,
               companies.name AS company_name, companies.industry, companies.size, companies.location,
               companies.website, companies.description, companies.contact_email
        FROM recruiters
        JOIN users ON users.id = recruiters.user_id
        LEFT JOIN companies ON companies.recruiter_id = recruiters.user_id
        WHERE recruiters.user_id = ? AND recruiters.approval = 'Pending' AND users.state = 'Active'
        """,
        (recruiter_id,),
    ).fetchone()


def decide(connection, admin_id, recruiter_id, decision, reason, decided_at):
    return connection.execute(
        """
        UPDATE recruiters SET approval = ?, reason = ?, decided_by = ?, decided_at = ?
        WHERE user_id = ? AND approval = 'Pending'
        """,
        (decision, reason, admin_id, decided_at, recruiter_id),
    ).rowcount == 1
