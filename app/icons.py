"""Station pictures: downloaded on demand and kept on disk.

The addresses come from a public directory that anyone can edit, so a picture
is fetched only from a public host, and its type and size are checked.
"""

import hashlib
import ipaddress
import socket
import threading
import time
from collections import OrderedDict
from collections.abc import Iterable
from pathlib import Path
from urllib.parse import urlparse

import httpx

from . import favorites
from .config import ICON_CACHE_DIR, USER_AGENT
from .models import Station

EXTENSIONS = {
    "image/gif": ".gif",
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/svg+xml": ".svg",
    "image/vnd.microsoft.icon": ".ico",
    "image/webp": ".webp",
    "image/x-icon": ".ico",
}
MEDIA_TYPES = {extension: media_type for media_type, extension in EXTENSIONS.items()}

MAX_BYTES = 3 * 1024 * 1024
MAX_FILES = 1000
MAX_REMEMBERED = 500
RETRY_AFTER = 300  # Seconds before a picture that failed is tried again.

# Picture addresses of recent search results, which are not in the database.
_search_favicons: OrderedDict[str, str] = OrderedDict()
_retry_at: OrderedDict[str, float] = OrderedDict()
_memory_lock = threading.Lock()

# Keeps parallel requests from downloading one picture twice. Each picture always
# uses the same lock of the set, so the number of locks does not grow.
_download_locks = [threading.Lock() for _ in range(64)]


def remember(stations: Iterable[Station]) -> None:
    """Note where the pictures of search results are."""
    with _memory_lock:
        for station in stations:
            _put(_search_favicons, station.id, station.favicon)


def find(station_id: str) -> Path | None:
    """Return the local picture of a station, downloading it when needed."""
    source_url = favorites.favicon_of(station_id)
    if not source_url:
        with _memory_lock:
            source_url = _search_favicons.get(station_id, "")
    if not source_url:
        return None

    digest = hashlib.sha256(source_url.encode())
    key = digest.hexdigest()
    with _download_locks[digest.digest()[0] % len(_download_locks)]:
        for extension in MEDIA_TYPES:
            path = ICON_CACHE_DIR / f"{key}{extension}"
            if path.exists():
                return path

        with _memory_lock:
            if _retry_at.get(key, 0) > time.monotonic():
                return None
        picture = _download(source_url)
        if picture is None:
            with _memory_lock:
                _put(_retry_at, key, time.monotonic() + RETRY_AFTER)
            return None

        content, extension = picture
        path = ICON_CACHE_DIR / f"{key}{extension}"
        ICON_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        # Write aside and rename, so a half-written file is never served.
        temporary = path.with_name(f"{path.name}.tmp")
        temporary.write_bytes(content)
        temporary.replace(path)
        return path


def prune() -> None:
    """Delete the oldest pictures. Called at startup, when nothing reads them."""
    if not ICON_CACHE_DIR.exists():
        return
    files = sorted(ICON_CACHE_DIR.iterdir(), key=lambda path: path.stat().st_mtime, reverse=True)
    for path in files[MAX_FILES:]:
        path.unlink()


def _put(memory: OrderedDict, key: str, value: str | float) -> None:
    """Store a value as the newest one and drop the oldest above the limit."""
    memory[key] = value
    memory.move_to_end(key)
    while len(memory) > MAX_REMEMBERED:
        memory.popitem(last=False)


def _download(url: str) -> tuple[bytes, str] | None:
    """Fetch a picture. Returns its content and file extension."""
    try:
        if not _is_public(url):
            return None
        # Redirects are not followed: they could lead into the home network.
        with httpx.stream("GET", url, headers={"User-Agent": USER_AGENT}, timeout=5) as response:
            response.raise_for_status()
            media_type = response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
            extension = EXTENSIONS.get(media_type)
            if extension is None:
                return None
            # Count the real bytes: the Content-Length header may be missing or wrong.
            content = bytearray()
            for chunk in response.iter_bytes():
                content += chunk
                if len(content) > MAX_BYTES:
                    return None
            return bytes(content), extension
    except (httpx.HTTPError, httpx.InvalidURL, ValueError, OSError):
        return None


def _is_public(url: str) -> bool:
    """Tell whether every address of the host is on the public internet."""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return False
    if parsed.username or parsed.password or parsed.port not in {None, 80, 443}:
        return False
    # getaddrinfo also accepts a plain IP address.
    addresses = socket.getaddrinfo(parsed.hostname, parsed.port or 443, type=socket.SOCK_STREAM)
    return bool(addresses) and all(ipaddress.ip_address(item[4][0]).is_global for item in addresses)
