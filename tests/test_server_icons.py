import os

import pytest

from app import favorites, icons
from fakes import make_row, make_station

URL = "https://pictures.test/logo"


@pytest.fixture(autouse=True)
def host_addresses(picture_hosts, monkeypatch):
    monkeypatch.setattr(icons.socket, "getaddrinfo", picture_hosts.resolve)


def save_with_picture(url: str = URL) -> None:
    favorites.save(make_station("jazz", "Jazz FM", favicon=url))


def test_serves_the_picture_of_a_favorite_and_keeps_it(client, picture_hosts):
    save_with_picture()
    picture_hosts.add(URL, b"png", "image/png; charset=binary")
    for _ in range(2):
        response = client.get("/api/icons/jazz")
        assert (response.status_code, response.content) == (200, b"png")
        assert response.headers["Content-Type"] == "image/png"
    assert picture_hosts.requests == [URL]


def test_serves_the_picture_of_a_search_result(client, picture_hosts, radio_browser):
    radio_browser.rows = [make_row("jazz", "Jazz FM", favicon=URL)]
    picture_hosts.add(URL)
    assert client.get("/api/icons/jazz").status_code == 404  # Nobody has searched yet.
    client.get("/api/search", params={"q": "jazz"})
    assert client.get("/api/icons/jazz").status_code == 200


def test_scripts_in_a_picture_may_not_run(client, picture_hosts):
    save_with_picture()
    picture_hosts.add(URL, b"<svg><script/></svg>", "image/svg+xml")
    headers = client.get("/api/icons/jazz").headers
    assert "default-src 'none'" in headers["Content-Security-Policy"]
    assert "sandbox" in headers["Content-Security-Policy"]
    assert headers["X-Content-Type-Options"] == "nosniff"


def test_a_picture_that_failed_is_not_tried_again_at_once(client, picture_hosts, monkeypatch):
    save_with_picture()
    assert client.get("/api/icons/jazz").status_code == 404
    picture_hosts.add(URL)
    assert client.get("/api/icons/jazz").status_code == 404
    assert len(picture_hosts.requests) == 1

    later = icons.time.monotonic() + icons.RETRY_AFTER + 1
    monkeypatch.setattr(icons.time, "monotonic", lambda: later)
    assert client.get("/api/icons/jazz").status_code == 200


@pytest.mark.parametrize(
    ("content", "media_type", "status"),
    [
        (b"<html>", "text/html", 200),
        (b"x" * (icons.MAX_BYTES + 1), "image/png", 200),
        (b"png", "image/png", 500),
    ],
    ids=["not a picture", "too large", "server error"],
)
def test_refuses_a_bad_picture(picture_hosts, data_dir, content, media_type, status):
    save_with_picture()
    picture_hosts.add(URL, content, media_type, status)
    assert icons.find("jazz") is None
    assert not (data_dir / "icons").exists()


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/logo",
        "http://192.168.1.1/logo",
        "http://169.254.169.254/logo",
        "http://[::1]/logo",
        "http://router.test/logo",
        "http://mixed.test/logo",
        "http://pictures.test:8080/logo",
        "http://user:password@pictures.test/logo",
        "file:///etc/passwd",
        "not an address",
    ],
)
def test_never_asks_a_host_that_is_not_public(picture_hosts, url):
    picture_hosts.addresses |= {"router.test": ["10.0.0.1"], "mixed.test": ["93.184.215.14", "10.0.0.1"]}
    picture_hosts.add(url)
    save_with_picture(url)
    assert icons.find("jazz") is None
    assert picture_hosts.requests == []


def test_does_not_follow_a_redirect(picture_hosts):
    save_with_picture()
    picture_hosts.add(URL, status=302)
    picture_hosts.responses[URL].headers["Location"] = "http://192.168.1.1/logo"
    assert icons.find("jazz") is None
    assert picture_hosts.requests == [URL]


def test_prune_keeps_the_newest_pictures(data_dir, monkeypatch):
    monkeypatch.setattr(icons, "MAX_FILES", 2)
    folder = data_dir / "icons"
    folder.mkdir()
    for age, name in enumerate(["new.png", "middle.png", "old.png"]):
        (folder / name).touch()
        os.utime(folder / name, (1000 - age, 1000 - age))
    icons.prune()
    assert {path.name for path in folder.iterdir()} == {"new.png", "middle.png"}
