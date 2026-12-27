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

SEARCH_URL = "https://all.api.radio-browser.info/json/stations/search"
MAX_RESULTS = 30

logger = logging.getLogger(__name__)


def search(query: str, country_code: str | None = None) -> list[Station]:
    """Find stations by name, by city or region, and by country, all at once.

    The directory cannot search all fields in one request, so each field gets its own.
    One failed request is not fatal: the others still give results.
    """
    terms = (query, *cities.names_for(query))
    # The directory matches country names case-sensitively, so a code is safer.
    country = ("countrycode", country_code.upper()) if country_code else ("country", query)
    lookups_by_field = [
        [("name", term) for term in terms],
        [("state", term) for term in terms],
        [country],
    ]

    with (
        httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=8) as client,
        ThreadPoolExecutor(max_workers=sum(map(len, lookups_by_field))) as pool,
    ):
        futures_by_field = [
            [pool.submit(_look_up, client, parameter, value) for parameter, value in lookups]
            for lookups in lookups_by_field
        ]
        found_by_field = [[future.result() for future in futures] for futures in futures_by_field]

    if all(found is None for field in found_by_field for found in field):
        raise DirectoryError
    return _mix([[station for found in field for station in found or []] for field in found_by_field])


def _look_up(client: httpx.Client, parameter: str, value: str) -> list[Station] | None:
    """Run one directory request. Returns None when it fails."""
    try:
        response = client.get(
            SEARCH_URL,
            params={
                parameter: value,
                "hidebroken": "true",
                "order": "clickcount",
                "reverse": "true",
                "limit": MAX_RESULTS,
            },
        )
        response.raise_for_status()
        rows = response.json()
        if not isinstance(rows, list):
            raise ValueError("the response is not a list")
    except (httpx.HTTPError, ValueError) as error:
        logger.warning("Radio Browser lookup by %s failed: %r", parameter, error)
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
            country=row.get("country") or "",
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
