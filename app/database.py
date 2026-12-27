"""The SQLite database: connections and tables."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from .config import DB_PATH


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    """Open a connection, then commit on success or roll back on an error."""
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialize() -> None:
    """Create what is missing. Existing data is kept."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with connect() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS stations (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                stream_url TEXT NOT NULL,
                homepage TEXT NOT NULL DEFAULT '',
                state TEXT NOT NULL DEFAULT '',
                region TEXT NOT NULL DEFAULT '',
                country TEXT NOT NULL DEFAULT '',
                country_code TEXT NOT NULL DEFAULT '',
                tags TEXT NOT NULL DEFAULT '',
                favicon TEXT NOT NULL DEFAULT '',
                codec TEXT NOT NULL DEFAULT '',
                bitrate INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        # Databases made by older versions lack some columns.
        existing = {row["name"] for row in connection.execute("PRAGMA table_info(stations)")}
        for column in ("state", "region", "country_code"):
            if column not in existing:
                connection.execute(f"ALTER TABLE stations ADD COLUMN {column} TEXT NOT NULL DEFAULT ''")

        connection.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
