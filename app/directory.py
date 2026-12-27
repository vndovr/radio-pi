"""Station search in the public Radio Browser directory."""

import hashlib
import logging
from concurrent.futures import ThreadPoolExecutor
from itertools import zip_longest
from typing import Any

import httpx
from pydantic import ValidationError

from . import cities
from .config import USER_AGENT
from .errors import DirectoryError
from .models import Station

API_URL = "https://all.api.radio-browser.info/json/stations"
MAX_RESULTS = 30

logger = logging.getLogger(__name__)


def search(query: str, country_code: str | None = None) -> list[Station]:
    """Find stations by name, by city or region, and by country, all at once.

    The directory cannot search all fields in one request, so each field gets its own.
    One failed request is not fatal: the others still give results.
    """
    # A city also gets a search by its local names in its own country.
    places = [(term, city.country_code) for city in cities.find(query) for term in city.terms]
    lookups_by_field = [
        [{"name": query}, *({"name": term, "countrycode": code} for term, code in places)],
        [{"state": query}, *({"state": term, "countrycode": code} for term, code in places)],
        # The directory matches country names case-sensitively, so a code is safer.
        [{"countrycode": country_code.upper()} if country_code else {"country": query}],
    ]

    with (
        httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=8) as client,
        ThreadPoolExecutor(max_workers=sum(map(len, lookups_by_field))) as pool,
    ):
        futures_by_field = [
            [pool.submit(_look_up, client, fields) for fields in lookups]
            for lookups in lookups_by_field
        ]
        found_by_field = [[future.result() for future in futures] for futures in futures_by_field]

    if all(found is None for field in found_by_field for found in field):
        raise DirectoryError
    return _mix([[station for found in field for station in found or []] for field in found_by_field])


def find_places(station_ids: list[str]) -> dict[str, tuple[str, str]]:
    """Return the region and country code of each known station. Empty when the directory is down."""
    if not station_ids:
        return {}
    try:
        with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=8) as client:
            rows = _request(client, "byuuid", {"uuids": ",".join(station_ids)})
    except (httpx.HTTPError, ValueError) as error:
        logger.warning("Radio Browser lookup of places failed: %r", error)
        return {}
    return {
        row["stationuuid"]: (row.get("iso_3166_2") or "", (row.get("countrycode") or "").upper())
        for row in rows
        if row.get("stationuuid")
    }


def _request(client: httpx.Client, path: str, params: dict[str, str | int]) -> list[dict[str, Any]]:
    response = client.get(f"{API_URL}/{path}", params=params)
    response.raise_for_status()
    rows = response.json()
    if not isinstance(rows, list):
        raise ValueError("the response is not a list")
    return rows


def _look_up(client: httpx.Client, fields: dict[str, str]) -> list[Station] | None:
    """Run one directory search. Returns None when it fails."""
    try:
        rows = _request(
            client,
            "search",
            {**fields, "hidebroken": "true", "order": "clickcount", "reverse": "true", "limit": MAX_RESULTS},
        )
    except (httpx.HTTPError, ValueError) as error:
        logger.warning("Radio Browser lookup by %s failed: %r", ", ".join(fields), error)
        return None
    return [station for row in rows if (station := _to_station(row))]


def _to_station(row: dict[str, Any]) -> Station | None:
    """Convert a directory record. Records without a usable stream are skipped."""
    stream_url = row.get("url_resolved") or row.get("url")
    if not stream_url:
        return None
    try:
        return Station(
            id=row.get("stationuuid") or hashlib.sha256(stream_url.encode()).hexdigest(),
            name=row.get("name") or "",
            stream_url=stream_url,
            homepage=row.get("homepage") or "",
            state=row.get("state") or "",
            region=row.get("iso_3166_2") or "",
            country=row.get("country") or "",
            country_code=(row.get("countrycode") or "").upper(),
            tags=row.get("tags") or "",
            favicon=row.get("favicon") or "",
            codec=row.get("codec") or "",
            bitrate=row.get("bitrate") or 0,
        )
    except ValidationError:
        return None


def _mix(stations_by_field: list[list[Station]]) -> list[Station]:
    """Take stations from each field in turn, so no field pushes out the others."""
    mixed: dict[str, Station] = {}
    for group in zip_longest(*stations_by_field):
        for station in group:
            if station is not None:
                mixed.setdefault(station.id, station)
    return list(mixed.values())[:MAX_RESULTS]
