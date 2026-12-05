import sqlite3
from collections.abc import Generator
from contextlib import closing, contextmanager
from pathlib import Path


class Database:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    @contextmanager
    def connection(self) -> Generator[sqlite3.Connection, None, None]:
        with closing(sqlite3.connect(self.path)) as connection:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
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
            connection.executescript(schema)
