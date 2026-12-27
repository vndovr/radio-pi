"""Cities by their names in every language of the page, for the station search.

The directory stores cities under their local names, and often only in the station name.
The page shows city names from the same files. See app/static/js/places.js.
"""

import json
import unicodedata
from functools import cache
from typing import NamedTuple

from .config import STATIC_DIR

MAX_CITIES = 2  # Santiago is in Chile and in Spain.


class City(NamedTuple):
    country_code: str
    terms: tuple[str, ...]  # Spellings to look for in the directory.


def find(name: str) -> list[City]:
    """Return the cities that a person may mean, in any language."""
    return _by_name().get(_simplify(name), [])[:MAX_CITIES]


@cache
def _by_name() -> dict[str, list[City]]:
    overrides = json.loads((STATIC_DIR / "places/overrides.json").read_text("utf-8"))
    cities = json.loads((STATIC_DIR / "places/cities.json").read_text("utf-8"))
    index: dict[str, list[City]] = {}
    for record in overrides["cities"] + cities:
        city = City(record["country"], tuple(record["terms"]))
        for name in {_simplify(name) for name in (*city.terms, *record["names"].values(), *record.get("others", ()))}:
            index.setdefault(name, []).append(city)
    return index


def _simplify(text: str) -> str:
    """Make different spellings equal, like simplify() in app/static/js/text.js."""
    text = "".join(char for char in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(char)[0] != "M")
    text = text.replace("ß", "ss").replace("ł", "l").replace("ı", "i").replace("ø", "o")
    return " ".join("".join(char if unicodedata.category(char)[0] in "LN" else " " for char in text).split())
