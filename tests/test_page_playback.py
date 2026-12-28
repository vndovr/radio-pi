"""Playing in the browser and on the device, and trying search results."""

import json
import time

from playwright.sync_api import expect

from app import favorites, main
from fakes import make_row, make_station

JAZZ = make_station("jazz", "Jazz FM", country_code="PL")
ROCK = make_station("rock", "Rock FM", country_code="PL")
BROKEN = make_station("broken", "Broken FM")


def remembered_station(radio) -> str:
    return json.loads(radio.page.evaluate("localStorage.getItem('radio-pi-last-station')"))["station"]["id"]


def find_news(radio, radio_browser) -> None:
    """Search for stations that are not in the favorites."""
    radio_browser.rows = [
        make_row("news-1", "News One"),
        make_row("news-2", "News Two"),
        make_row("news-broken", "News Broken"),
    ]
    radio.search("news")
    expect(radio.results).to_have_count(3)


def test_a_first_visit_leads_to_the_search(radio):
    radio.open()
    radio.expect_player("Choose a station", "Search below or open favorites")
    radio.in_browser.click()
    expect(radio.search_field).to_be_focused()


def test_plays_a_favorite_and_remembers_it(radio):
    radio.open(JAZZ, ROCK)
    radio.play_favorite("Jazz FM")
    radio.expect_player("Jazz FM", "Playing in browser")
    assert radio.is_audible()

    radio.in_browser.click()
    radio.expect_player("Jazz FM", "Stopped")
    assert not radio.is_audible()

    radio.reload()
    radio.expect_player("Jazz FM", "Stopped")


def test_says_when_a_station_does_not_open(radio):
    radio.open(BROKEN)
    radio.play_favorite("Broken FM")
    radio.expect_player("Broken FM", "This station does not open in the browser")


def test_a_pause_from_outside_the_page_stops_the_station(radio):
    radio.open(JAZZ)
    radio.play_favorite("Jazz FM")
    radio.expect_player("Jazz FM", "Playing in browser")
    radio.page.evaluate("document.querySelector('#audio').pause()")
    radio.expect_player("Jazz FM", "Stopped")


# Trying a search result.


def test_the_previous_station_returns_after_a_try(radio, radio_browser):
    radio.open(JAZZ)
    radio.play_favorite("Jazz FM")
    radio.expect_player("Jazz FM", "Playing in browser")
    find_news(radio, radio_browser)
    for name in ["News One", "News Two"]:
        radio.try_result(name)
        radio.expect_player(name, "Playing in browser")
        assert remembered_station(radio) == "jazz"

    radio.try_result("News Two")  # The same button stops it.
    radio.expect_player("Jazz FM", "Stopped")


def test_a_result_that_failed_gives_way_when_the_search_is_cleared(radio, radio_browser):
    radio.open(JAZZ)
    radio.play_favorite("Jazz FM")
    radio.expect_player("Jazz FM", "Playing in browser")
    find_news(radio, radio_browser)
    radio.try_result("News Broken")
    radio.expect_player("News Broken", "This station does not open in the browser")

    radio.search("")
    radio.expect_player("Jazz FM", "Stopped")


def test_clearing_the_search_does_not_stop_a_try(radio, radio_browser):
    radio.open(JAZZ)
    find_news(radio, radio_browser)
    radio.try_result("News One")
    radio.expect_player("News One", "Playing in browser")
    radio.search("")
    expect(radio.results).to_have_count(0)
    radio.expect_player("News One", "Playing in browser")


def test_saving_a_station_while_trying_it_keeps_it(radio, radio_browser):
    radio.open(JAZZ)
    radio.play_favorite("Jazz FM")
    radio.expect_player("Jazz FM", "Playing in browser")
    find_news(radio, radio_browser)
    radio.try_result("News One")
    radio.expect_player("News One", "Playing in browser")
    radio.heart(radio.results, "News One").click()
    expect(radio.favorites).to_have_count(2)

    radio.in_browser.click()
    radio.expect_player("News One", "Stopped")
    assert remembered_station(radio) == "news-1"


def test_a_try_on_the_device_survives_a_reload(radio, radio_browser):
    radio.open(JAZZ)
    radio.play_favorite("Jazz FM")
    radio.on_device.click()
    radio.expect_player("Jazz FM", "Playing on device")
    find_news(radio, radio_browser)
    radio.try_result("News One")
    radio.expect_player("News One", "Playing on device")

    radio.reload()
    radio.expect_player("News One", "Playing on device")
    radio.on_device.click()
    radio.expect_player("Jazz FM", "Stopped")


# The device.


def test_moves_the_sound_to_the_device_and_back(radio):
    radio.open(JAZZ)
    radio.play_favorite("Jazz FM")
    radio.expect_player("Jazz FM", "Playing in browser")

    radio.on_device.click()
    radio.expect_player("Jazz FM", "Playing on device")
    assert main.pi_player.status().station.id == "jazz"
    assert not radio.is_audible()

    with radio.page.expect_response("**/api/player/pi/stop"):
        radio.in_browser.click()
    radio.expect_player("Jazz FM", "Playing in browser")
    assert radio.is_audible()
    assert not main.pi_player.status().playing


def test_the_browser_plays_on_when_the_device_cannot(radio, monkeypatch, tmp_path):
    radio.open(JAZZ)
    radio.play_favorite("Jazz FM")
    radio.expect_player("Jazz FM", "Playing in browser")
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))  # No mpv there.

    radio.on_device.click()
    expect(radio.toast).to_contain_text("The player (mpv) is missing on the device")
    radio.expect_player("Jazz FM", "Playing in browser")
    assert radio.is_audible()


def test_shows_that_a_stream_broke_on_the_device(radio):
    radio.open(BROKEN)
    radio.play_favorite("Broken FM")
    radio.expect_player("Broken FM", "This station does not open in the browser")
    with radio.page.expect_response("**/api/player/pi/start"):
        radio.on_device.click()
    while main.pi_player.status().playing:
        time.sleep(0.02)  # mpv is about to give up.
    radio.ask_device()
    radio.expect_player("Broken FM", "This station does not open on the device")


def test_follows_what_another_page_does_with_the_device(radio):
    radio.open(JAZZ)
    main.pi_player.start(ROCK)
    radio.ask_device()
    radio.expect_player("Rock FM", "Playing on device")

    main.pi_player.stop()
    radio.ask_device()
    radio.expect_player("Rock FM", "Stopped")


def test_another_page_does_not_take_over_the_browser(radio):
    radio.open(JAZZ)
    radio.play_favorite("Jazz FM")
    radio.expect_player("Jazz FM", "Playing in browser")
    main.pi_player.start(ROCK)
    radio.ask_device()
    radio.expect_player("Jazz FM", "Playing in browser")


def test_explains_that_sound_on_the_device_is_off(radio, monkeypatch):
    radio.open(JAZZ)
    monkeypatch.setattr("app.player.PI_AUDIO_ENABLED", False)
    radio.ask_device()
    expect(radio.on_device).to_have_attribute("aria-disabled", "true")
    radio.on_device.click(force=True)  # It looks disabled, but it answers.
    expect(radio.toast).to_contain_text("Sound on the device is off")


# Favorites and search.


def test_a_removed_favorite_can_come_back(radio):
    radio.open(JAZZ, ROCK)
    radio.open_favorites()
    radio.heart(radio.favorites, "Jazz FM").click()
    expect(radio.favorites).to_have_count(1)
    radio.toast.get_by_role("button", name="Undo").click()
    expect(radio.favorites).to_have_count(2)
    assert favorites.list_all() == [JAZZ, ROCK]


def test_the_search_explains_an_empty_or_failed_result(radio, radio_browser):
    radio.open()
    radio.search("nothing")
    expect(radio.search_status).to_have_text("Nothing found")
    radio_browser.down = True
    radio.search("jazz")
    expect(radio.search_status).to_have_text("The station directory is not responding")


def test_searches_while_typing(radio, radio_browser):
    radio_browser.rows = [make_row("jazz", "Jazz FM")]
    radio.open()
    radio.search_field.press_sequentially("jazz")
    expect(radio.results).to_have_count(1)


def test_a_country_in_another_language_is_sent_as_a_code(radio, radio_browser):
    radio_browser.rows = [make_row("tok", "Tok FM", country="Poland", countrycode="PL")]
    radio.open()
    radio.search("Польша")
    expect(radio.results).to_have_count(1)
