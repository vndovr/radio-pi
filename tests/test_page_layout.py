"""Long names must not break the page, on a desktop or on a phone."""

import pytest
from playwright.sync_api import expect

from fakes import make_row, make_station

LONG = "Radio " + "Incredibly Long Station Name " * 8 + "End"
SHORT_STATION = make_station("short", "Jazz", country="Poland", country_code="PL")
LONG_STATION = make_station(
    "long", LONG, state="A Region With a Very Long Name " * 5, country="Poland", country_code="PL",
    tags="nineteen characters,another long genre,one more long genre", codec="AAC+", bitrate=320,
)
CONTROLS = ["#volume-button", "#volume-slider", "[data-output=browser]", "[data-output=pi]", "#search-input"]


@pytest.fixture(params=[(1280, 800), (390, 844), (320, 568)], ids=["desktop", "phone", "small phone"])
def radio(radio, request):
    width, height = request.param
    radio.page.set_viewport_size({"width": width, "height": height})
    return radio


def overflow(radio) -> int:
    """How many pixels the page is wider than the window. Negative with space for a scrollbar."""
    return radio.page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")


def test_the_controls_stay_in_place(radio):
    radio.open(SHORT_STATION, LONG_STATION)
    positions = []
    for name in ["Jazz", LONG]:
        radio.play_favorite(name)
        radio.expect_player(name, "Playing in browser")
        positions.append([radio.page.locator(control).bounding_box() for control in CONTROLS])
        assert overflow(radio) <= 0
    assert positions[0] == positions[1]


def test_the_words_of_every_language_fit(radio):
    radio.open(LONG_STATION)
    radio.play_favorite(LONG)
    radio.expect_player(LONG, "Playing in browser")
    heights = set()
    for option in radio.page.locator("[data-language]").all():
        language = option.text_content()
        option.dispatch_event("click")  # Without opening the list each time.
        expect(radio.page.locator("#language-name")).to_have_text(language)
        assert overflow(radio) <= 0, language
        heights.add(radio.page.locator("#player").bounding_box()["height"])
    assert len(heights) == 1


def test_all_rows_of_a_list_are_equally_high(radio, radio_browser):
    radio_browser.rows = [make_row("1", "Radio"), make_row("2", LONG, state="Long " * 40)]
    radio.open(SHORT_STATION, LONG_STATION)
    radio.open_favorites()
    check_rows(radio, radio.favorites)
    radio.search("radio")
    expect(radio.results).to_have_count(2)
    check_rows(radio, radio.results)


def check_rows(radio, rows) -> None:
    # The rows themselves differ by the line between them.
    short, long = (button.bounding_box() for button in rows.locator(".station-play").all())
    assert short["height"] == long["height"]
    # The heart is still inside the window.
    for heart in rows.locator(".heart-button").all():
        box = heart.bounding_box()
        assert box["x"] + box["width"] <= radio.page.viewport_size["width"]
    assert overflow(radio) <= 0


def test_a_cut_name_is_shown_in_full_on_hover(radio):
    radio.open(SHORT_STATION, LONG_STATION)
    radio.play_favorite(LONG)
    radio.name.hover()
    expect(radio.name).to_have_attribute("title", LONG)
    radio.play_favorite("Jazz")
    radio.expect_player("Jazz", "Playing in browser")
    radio.page.mouse.move(0, 0)
    radio.name.hover()
    expect(radio.name).to_have_attribute("title", "")
