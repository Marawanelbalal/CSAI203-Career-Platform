import sqlite3
from collections.abc import Generator
from contextlib import closing, contextmanager
from pathlib import Path

from flask import current_app, g, has_request_context


def close_request_connection(error=None):
    connection = g.pop("portal_connection", None)
    if connection is not None:
        connection.close()


class Database:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def _connect(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @contextmanager
    def connection(self) -> Generator[sqlite3.Connection, None, None]:
        if has_request_context() and current_app.extensions.get("database") is self:
            if "portal_connection" not in g:
                g.portal_connection = self._connect()
            yield g.portal_connection
            return
        with closing(self._connect()) as connection:
            yield connection

    @contextmanager
    def transaction(self) -> Generator[sqlite3.Connection, None, None]:
        with self.connection() as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            yield connection

    def initialize(self) -> None:
        schema_path = Path(__file__).resolve().parents[2] / "deployment" / "schema.sql"
        schema = schema_path.read_text(encoding="utf-8")
        self.path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        with self.connection() as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.executescript(schema)
