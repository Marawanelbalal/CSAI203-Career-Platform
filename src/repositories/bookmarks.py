def open_listing(connection, listing_id):
    return connection.execute(
        "SELECT 1 FROM listings WHERE id = ? AND state = 'Open' AND removed = 0 "
        "AND datetime(deadline) >= datetime('now')",
        (listing_id,),
    ).fetchone()


def save(connection, student_id, listing_id):
    connection.execute(
        "INSERT OR IGNORE INTO bookmarks(student_id, listing_id) VALUES (?, ?)",
        (student_id, listing_id),
    )


def remove(connection, student_id, listing_id):
    connection.execute(
        "DELETE FROM bookmarks WHERE student_id = ? AND listing_id = ?",
        (student_id, listing_id),
    )


def is_saved(connection, student_id, listing_id):
    return connection.execute(
        "SELECT 1 FROM bookmarks WHERE student_id = ? AND listing_id = ?",
        (student_id, listing_id),
    ).fetchone()


def for_student(connection, student_id):
    return connection.execute(
        """
        SELECT l.id, l.title, l.kind, l.location, l.mode, l.deadline, l.pay,
               c.name AS company_name, b.created_at AS saved_at,
               CASE WHEN l.state = 'Open' AND l.removed = 0
                         AND datetime(l.deadline) >= datetime('now')
                    THEN 1 ELSE 0 END AS available
        FROM bookmarks b
        JOIN listings l ON l.id = b.listing_id
        JOIN companies c ON c.id = l.company_id
        WHERE b.student_id = ?
        ORDER BY datetime(b.created_at) DESC, l.id DESC
        """,
        (student_id,),
    ).fetchall()
