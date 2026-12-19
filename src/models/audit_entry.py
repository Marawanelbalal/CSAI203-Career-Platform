import sqlite3

from src.models.time_utils import format_cairo
from src.services.database import Database


def record(
    connection: sqlite3.Connection, actor_id: int, action: str, *, reason: str | None = None,
    target_user_id: int | None = None, target_listing_id: int | None = None,
) -> None:
    connection.execute(
        """
        INSERT INTO audit_entries (actor_id, target_user_id, target_listing_id, action, reason)
        VALUES (?, ?, ?, ?, ?)
        """,
        (actor_id, target_user_id, target_listing_id, action, reason or None),
    )


def recent(database: Database, limit: int = 20) -> list[dict]:
    with database.connection() as connection:
        rows = connection.execute(
            """
            SELECT audit_entries.action, audit_entries.reason, audit_entries.occurred_at,
                   actors.full_name AS actor_name, targets.email AS target_email, listings.title AS listing_title
            FROM audit_entries
            JOIN users AS actors ON actors.id = audit_entries.actor_id
            LEFT JOIN users AS targets ON targets.id = audit_entries.target_user_id
            LEFT JOIN listings ON listings.id = audit_entries.target_listing_id
            ORDER BY audit_entries.occurred_at DESC, audit_entries.id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    entries = []
    for row in rows:
        entry = dict(row)
        entry["occurred_display"] = format_cairo(entry["occurred_at"])
        entries.append(entry)
    return entries