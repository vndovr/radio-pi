"""Stand-ins for Radio Browser, for the hosts of station pictures, and for mpv."""

import json
from contextlib import contextmanager
from pathlib import Path

import httpx

from app.models import Station

RealClient = httpx.Client  # The tests replace httpx.Client itself.


def make_station(station_id: str, name: str, **fields) -> Station:
    return Station(id=station_id, name=name, stream_url=f"http://radio.test/{station_id}", **fields)


def make_row(station_id: str, name: str, **fields) -> dict:
    """A record as Radio Browser sends it."""
    return {"stationuuid": station_id, "name": name, "url_resolved": f"http://radio.test/{station_id}", **fields}


class FakeDirectory:
    """Radio Browser with a few stations. It compares fields the way the real one does."""

    def __init__(self) -> None:
        self.rows: list[dict] = []
        self.requests: list[dict[str, str]] = []
        self.broken_fields: set[str] = set()  # Searches by these fields fail.
        self.down = False

    def client(self, **options) -> httpx.Client:
        return RealClient(transport=httpx.MockTransport(self._answer), **options)

    def _answer(self, request: httpx.Request) -> httpx.Response:
        fields = dict(request.url.params)
        self.requests.append(fields)
        if self.down:
            raise httpx.ConnectError("no connection", request=request)
        if self.broken_fields & fields.keys():
            return httpx.Response(500)
        if request.url.path.endswith("/byuuid"):
            wanted = fields["uuids"].split(",")
            return httpx.Response(200, json=[row for row in self.rows if row["stationuuid"] in wanted])
        found = [row for row in self.rows if self._matches(row, fields)]
        return httpx.Response(200, json=found[: int(fields["limit"])])

    @staticmethod
    def _matches(row: dict, fields: dict[str, str]) -> bool:
        return (
            fields.get("name", "").lower() in row.get("name", "").lower()
            and fields.get("state", "").lower() in row.get("state", "").lower()
            and fields.get("country", "") in row.get("country", "")  # Case-sensitive.
            and fields.get("countrycode", row.get("countrycode")) == row.get("countrycode")
        )


class FakePictureHosts:
    """Hosts of station pictures. Each address has one response."""

    def __init__(self) -> None:
        self.responses: dict[str, httpx.Response] = {}
        self.addresses = {"pictures.test": ["93.184.215.14"]}
        self.requests: list[str] = []

    def add(self, url: str, content: bytes = b"picture", media_type: str = "image/png", status: int = 200) -> None:
        self.responses[url] = httpx.Response(status, content=content, headers={"Content-Type": media_type})

    @contextmanager
    def stream(self, method: str, url: str, *, timeout: float, **options):
        with (
            RealClient(transport=httpx.MockTransport(self._answer), timeout=timeout) as client,
            client.stream(method, url, **options) as response,
        ):
            yield response

    def resolve(self, host: str, port: int, **_) -> list[tuple]:
        """Replaces socket.getaddrinfo. A host that is not listed is its own address."""
        return [(None, None, None, "", (address, port)) for address in self.addresses.get(host, [host])]

    def _answer(self, request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        self.requests.append(url)
        return self.responses.get(url) or httpx.Response(404)


class FakeMpv:
    """What fake_mpv.py wrote down."""

    def __init__(self, log: Path) -> None:
        self._log = log

    @property
    def starts(self) -> list[list[str]]:
        return [record["arguments"] for record in self._records() if "arguments" in record]

    @property
    def commands(self) -> list[list]:
        return [record["command"] for record in self._records() if "command" in record]

    def _records(self) -> list[dict]:
        return [json.loads(line) for line in self._log.read_text("utf-8").splitlines()]
