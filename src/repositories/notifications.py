import sqlite3


def notify(connection: sqlite3.Connection, recipient_id: int, event_key: str, message: str) -> None:
    connection.execute(
        "INSERT INTO notifications(recipient_id, event_key, message) VALUES (?, ?, ?) "
        "ON CONFLICT(recipient_id, event_key) DO NOTHING",
        (recipient_id, event_key, message),
    )


def inbox(connection, recipient_id, recent):
    return connection.execute(
        "SELECT id, message, created_at, read_at FROM notifications "
        "WHERE recipient_id = ? AND datetime(created_at) >= datetime('now', ?) "
        "ORDER BY datetime(created_at) DESC, id DESC",
        (recipient_id, recent),
    ).fetchall()


def unread_count(connection, recipient_id, recent):
    return connection.execute(
        "SELECT COUNT(*) FROM notifications WHERE recipient_id = ? AND read_at IS NULL "
        "AND datetime(created_at) >= datetime('now', ?)",
        (recipient_id, recent),
    ).fetchone()


def mark_read(connection, recipient_id, notification_id):
    updated = connection.execute(
        "UPDATE notifications SET read_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') "
        "WHERE id = ? AND recipient_id = ? AND read_at IS NULL",
        (notification_id, recipient_id),
    )
    if updated.rowcount:
        return True
    owned = connection.execute(
        "SELECT 1 FROM notifications WHERE id = ? AND recipient_id = ?",
        (notification_id, recipient_id),
    ).fetchone()
    return owned is not None


def mark_all_read(connection, recipient_id):
    updated = connection.execute(
        "UPDATE notifications SET read_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') "
        "WHERE recipient_id = ? AND read_at IS NULL",
        (recipient_id,),
    )
    return int(updated.rowcount)
