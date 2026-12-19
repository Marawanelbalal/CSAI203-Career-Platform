def statistics(connection, since, until, limit):
    role_counts = {
        row["role"]: row["total"]
        for row in connection.execute(
            "SELECT role, COUNT(*) AS total FROM users "
            "WHERE datetime(created_at) >= datetime(?) AND datetime(created_at) < datetime(?) "
            "GROUP BY role",
            (since, until),
        )
    }
    status_counts = {
        row["status"]: row["total"]
        for row in connection.execute(
            "SELECT status, COUNT(*) AS total FROM applications "
            "WHERE datetime(submitted_at) >= datetime(?) AND datetime(submitted_at) < datetime(?) "
            "GROUP BY status",
            (since, until),
        )
    }
    per_listing = connection.execute(
        "SELECT l.id AS listing_id, l.title, c.name AS company_name, COUNT(*) AS total "
        "FROM applications a JOIN listings l ON l.id = a.listing_id "
        "JOIN companies c ON c.id = l.company_id "
        "WHERE datetime(a.submitted_at) >= datetime(?) AND datetime(a.submitted_at) < datetime(?) "
        "GROUP BY l.id ORDER BY total DESC, l.id LIMIT ?",
        (since, until, limit),
    ).fetchall()
    active_listings = connection.execute(
        "SELECT COUNT(*) FROM listings WHERE state = 'Open' AND removed = 0 "
        "AND datetime(deadline) >= datetime('now')"
    ).fetchone()[0]
    scheduled_interviews = connection.execute(
        "SELECT COUNT(*) FROM interview_slots "
        "WHERE state NOT IN ('Canceled', 'Declined') AND datetime(start_at) >= datetime('now')"
    ).fetchone()[0]

    return role_counts, status_counts, per_listing, active_listings, scheduled_interviews
