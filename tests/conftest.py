"""What the tests share. No test touches the internet, a sound device or real data."""

import os
import sys
import tempfile
import threading
import time
from pathlib import Path

# The app reads its settings when it is imported, so this comes first.
os.environ["RADIO_DB_PATH"] = str(Path(tempfile.mkdtemp(prefix="radio-pi-tests-")) / "radio.db")

import pytest
import uvicorn
from fastapi.testclient import TestClient
from playwright.sync_api import Page, expect, sync_playwright

from app import database, directory, icons, main, player
from fakes import FakeDirectory, FakeMpv, FakePictureHosts
from page_helpers import RadioPage, audio_file

expect.set_options(timeout=5000)


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch) -> Path:
    """An empty data folder for each test."""
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "radio.db")
    monkeypatch.setattr(icons, "ICON_CACHE_DIR", tmp_path / "icons")
    monkeypatch.setattr(icons, "_search_favicons", type(icons._search_favicons)())
    monkeypatch.setattr(icons, "_retry_at", type(icons._retry_at)())
    database.initialize()
    return tmp_path


@pytest.fixture(autouse=True)
def radio_browser(monkeypatch) -> FakeDirectory:
    fake = FakeDirectory()
    monkeypatch.setattr(directory.httpx, "Client", fake.client)
    return fake


@pytest.fixture(autouse=True)
def picture_hosts(monkeypatch) -> FakePictureHosts:
    fake = FakePictureHosts()
    monkeypatch.setattr(icons.httpx, "stream", fake.stream)
    return fake


@pytest.fixture(autouse=True)
def mpv(tmp_path, monkeypatch) -> FakeMpv:
    """Sound on the device is on, and "mpv" starts fake_mpv.py."""
    folder = tmp_path / "bin"
    folder.mkdir()
    command = folder / "mpv"
    command.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{Path(__file__).with_name("fake_mpv.py")}" "$@"\n')
    command.chmod(0o755)
    log = tmp_path / "mpv.log"
    log.touch()
    monkeypatch.setenv("PATH", str(folder), prepend=os.pathsep)
    monkeypatch.setenv("FAKE_MPV_LOG", str(log))
    monkeypatch.setattr(player, "PI_AUDIO_ENABLED", True)
    monkeypatch.setattr(main, "pi_player", player.PiPlayer())
    return FakeMpv(log)


@pytest.fixture
def client(mpv):
    """The running app, without a browser."""
    with TestClient(main.app) as client:
        yield client


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        yield browser
        browser.close()


@pytest.fixture
def server(mpv):
    """The running app at a real address, for a browser."""
    server = uvicorn.Server(uvicorn.Config(main.app, port=0, log_level="warning", timeout_graceful_shutdown=1))
    thread = threading.Thread(target=server.run)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started:
        assert thread.is_alive() and time.monotonic() < deadline, "the server did not start"
        time.sleep(0.01)
    yield f"http://127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}"
    server.should_exit = True
    thread.join()


@pytest.fixture
def radio(browser, server):
    """The page. A test prepares the server, then calls radio.open()."""
    context = browser.new_context(base_url=server, viewport={"width": 1280, "height": 800})
    context.set_default_timeout(5000)
    page: Page = context.new_page()
    problems: list[str] = []
    page.on("pageerror", lambda error: problems.append(str(error)))

    def answer_outside(route) -> None:
        """Streams are the only thing the page may load from elsewhere."""
        url = route.request.url
        if not url.startswith("http://radio.test/"):
            problems.append(f"unexpected request: {url}")
            route.abort()
        elif "broken" in url:
            route.fulfill(status=404)
        else:
            route.fulfill(body=audio_file(), content_type="audio/wav")

    context.route(lambda url: not url.startswith(server), answer_outside)
    yield RadioPage(page)
    context.close()
    assert not problems
