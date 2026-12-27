"""Choices made on the page that the server must remember, stored in SQLite."""

from .database import connect

DEFAULT_VOLUME = 100


def load_volume() -> int:
    with connect() as connection:
        row = connection.execute("SELECT value FROM settings WHERE key = 'volume'").fetchone()
    return int(row["value"]) if row else DEFAULT_VOLUME


def save_volume(volume: int) -> None:
    with connect() as connection:
        connection.execute(
            "INSERT INTO settings (key, value) VALUES ('volume', ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (str(volume),),
        )
