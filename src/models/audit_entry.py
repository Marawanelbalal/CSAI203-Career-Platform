from src.models.time_utils import format_cairo
from src.repositories import audit
from src.services.database import Database


def recent(database: Database, limit: int = 20) -> list[dict]:
    with database.connection() as connection:
        rows = audit.recent(connection, limit)
    entries = []
    for row in rows:
        entry = dict(row)
        entry["occurred_display"] = format_cairo(entry["occurred_at"])
        entries.append(entry)
    return entries
