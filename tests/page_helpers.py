"""Short names for what a person does and sees on the page."""

import io
import wave
from functools import cache

from playwright.sync_api import Locator, Page, expect

from app import favorites
from app.models import Station


@cache
def audio_file() -> bytes:
    """A minute of silence."""
    file = io.BytesIO()
    with wave.open(file, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(1)
        audio.setframerate(8000)
        audio.writeframes(b"\x80" * 8000 * 60)
    return file.getvalue()


class RadioPage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.name = page.locator("#now-name")
        self.place = page.locator("#now-place")
        self.status = page.locator("#status")
        self.toast = page.locator("#toast")
        self.slider = page.locator("#volume-slider")
        self.mute = page.locator("#volume-button")
        self.in_browser = page.locator("[data-output=browser]")
        self.on_device = page.locator("[data-output=pi]")
        self.favorites = page.locator("#favorites-list .station")
        self.results = page.locator("#results-list .station")
        self.search_field = page.locator("#search-input")
        self.search_status = page.locator("#search-status")

    def open(self, *saved: Station) -> None:
        """Open the page, with these stations in the favorites."""
        for station in saved:
            favorites.save(station)
        self.page.goto("/")
        self.wait_until_ready()

    def reload(self) -> None:
        self.page.reload()
        self.wait_until_ready()

    def wait_until_ready(self) -> None:
        expect(self.favorites).to_have_count(len(favorites.list_all()))
        # The first answer about the device has arrived.
        expect(self.on_device).to_have_attribute("aria-disabled", "false")

    def open_favorites(self) -> None:
        """They are already open for someone without a station."""
        if self.page.locator("#favorites").is_hidden():
            self.page.locator("#favorites-toggle").click()

    def play_favorite(self, name: str) -> None:
        self.open_favorites()
        self.row(self.favorites, name).locator(".station-play").click()

    def search(self, query: str) -> None:
        self.search_field.fill(query)
        self.search_field.press("Enter")

    def try_result(self, name: str) -> None:
        self.row(self.results, name).locator(".result-button").click()

    def heart(self, rows: Locator, name: str) -> Locator:
        return self.row(rows, name).locator(".heart-button")

    def row(self, rows: Locator, name: str) -> Locator:
        return rows.filter(has=self.page.get_by_text(name, exact=True))

    def choose_language(self, name: str) -> None:
        self.page.locator("#language-button").click()
        self.page.get_by_role("option", name=name, exact=True).click()

    def ask_device(self) -> None:
        """Do now what the page does every few seconds."""
        with self.page.expect_response("**/api/player/pi"):
            self.page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")

    def expect_player(self, name: str, status: str) -> None:
        expect(self.name).to_have_text(name)
        expect(self.status).to_have_text(status)

    def is_audible(self) -> bool:
        return self.page.evaluate("!document.querySelector('#audio').paused")
