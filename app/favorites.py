"""Favorite stations, stored in SQLite."""

from . import directory
from .database import connect
from .models import Station

# The columns that hold a station. The table also has created_at, filled in by SQLite.
COLUMNS = tuple(Station.model_fields)


def list_all() -> list[Station]:
    with connect() as connection:
        rows = connection.execute("SELECT * FROM stations ORDER BY name = '', name COLLATE NOCASE").fetchall()
    return [Station(**row) for row in rows]


def save(station: Station) -> None:
    """Add a station, or update it when it is already saved."""
    # Only the names of our own model fields go into the SQL text, never user input.
    names = ", ".join(COLUMNS)
    values = ", ".join(f":{column}" for column in COLUMNS)
    updates = ", ".join(f"{column} = excluded.{column}" for column in COLUMNS if column != "id")
    with connect() as connection:
        connection.execute(
            f"INSERT INTO stations ({names}) VALUES ({values}) ON CONFLICT(id) DO UPDATE SET {updates}",
            station.model_dump(),
        )


def add_places() -> None:
    """Look up the region and country code of stations saved by older versions."""
    with connect() as connection:
        rows = connection.execute("SELECT id FROM stations WHERE region = '' AND country_code = ''").fetchall()
    places = directory.find_places([row["id"] for row in rows])
    with connect() as connection:
        connection.executemany(
            "UPDATE stations SET region = ?, country_code = ? WHERE id = ?",
            [(region, country_code, station_id) for station_id, (region, country_code) in places.items()],
        )


def delete(station_id: str) -> None:
    with connect() as connection:
        connection.execute("DELETE FROM stations WHERE id = ?", (station_id,))


def favicon_of(station_id: str) -> str:
    """Return the picture address of a saved station, or an empty string."""
    with connect() as connection:
        row = connection.execute("SELECT favicon FROM stations WHERE id = ?", (station_id,)).fetchone()
    return row["favicon"] if row else ""
