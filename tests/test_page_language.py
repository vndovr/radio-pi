"""The language of the page, and the names of places in it."""

import json

import pytest
from playwright.sync_api import expect

from app import config
from fakes import make_station

KRAKOW = make_station("krakow", "Radio Kraków", state="Kraków", country="Poland", country_code="PL")
MINSK = make_station("minsk", "Unistar", region="BY-HM", state="Gorod Minsk", country="Belarus", country_code="BY")
PLACES = config.STATIC_DIR / "places"


def import_translations(radio) -> dict:
    return radio.page.evaluate("import('/static/js/translations.js').then((module) => module.translations)")


def test_changes_the_language_and_remembers_it(radio):
    radio.open(KRAKOW)
    radio.play_favorite("Radio Kraków")
    radio.expect_player("Radio Kraków", "Playing in browser")
    expect(radio.place).to_have_text("Krakow, Poland")

    radio.choose_language("Русский")
    radio.expect_player("Radio Kraków", "Играет в браузере")
    expect(radio.place).to_have_text("Краков, Польша")
    expect(radio.search_field).to_have_attribute("placeholder", "Станция, город или страна")
    expect(radio.page.locator("html")).to_have_attribute("lang", "ru")

    radio.reload()
    radio.expect_player("Radio Kraków", "Остановлено")
    expect(radio.page.locator("#language-name")).to_have_text("Русский")


def test_the_language_can_be_chosen_with_the_keyboard(radio):
    radio.open()
    radio.page.locator("#language-button").focus()
    for key in ["ArrowDown", "Home", "ArrowDown", "Enter"]:
        radio.page.keyboard.press(key)
    expect(radio.page.locator("html")).to_have_attribute("lang", "cs")
    expect(radio.page.locator("#language-list")).to_be_hidden()
    expect(radio.page.locator("#language-button")).to_be_focused()


@pytest.mark.xfail(
    strict=True,
    reason="The search field covers four languages in the open list. Remove this mark when that is fixed.",
)
def test_nothing_covers_the_open_list(radio):
    radio.open()
    radio.page.locator("#language-button").click()
    covered = radio.page.locator("[data-language]").evaluate_all("""(options) => options.filter((option) => {
        const { x, y, width, height } = option.getBoundingClientRect();
        return document.elementFromPoint(x + width / 2, y + height / 2) !== option;
    }).map((option) => option.textContent)""")
    assert covered == []


def test_an_unknown_stored_language_becomes_english(radio):
    radio.page.add_init_script("localStorage.setItem('radio-pi-language', 'xx')")
    radio.open()
    radio.expect_player("Choose a station", "Search below or open favorites")


def test_every_language_is_complete(radio):
    radio.open()
    translations = import_translations(radio)
    in_menu = radio.page.locator("[data-language]").evaluate_all("(items) => items.map((item) => item.dataset.language)")
    assert sorted(in_menu) == sorted(translations)
    for language, words in translations.items():
        assert words.keys() == translations["en"].keys(), language
        assert all(words.values()), language
        for key, text in words.items():
            for value in ("{name}", "{status}"):
                assert (value in text) == (value in translations["en"][key]), f"{language}: {key}"
        assert (PLACES / f"{language}.json").exists(), language


def test_a_region_code_gives_the_name_of_the_place(radio):
    radio.open(MINSK)
    radio.play_favorite("Unistar")
    expect(radio.place).to_have_text("Minsk, Belarus")


def test_an_unknown_place_keeps_its_name_from_the_directory(radio):
    radio.open(make_station("x", "Village FM", state="Little Village", country="Poland", country_code="PL"))
    radio.play_favorite("Village FM")
    expect(radio.place).to_have_text("Little Village, Poland")


def test_names_from_the_overrides_win(radio):
    overrides = {
        "countries": {"en": {"BY": "My country"}},
        "places": {"en": {"BY-HM": "My region"}},
        "cities": [{"country": "PL", "terms": ["Kraków"], "names": {"en": "My city"}}],
    }
    radio.page.route("**/places/overrides.json", lambda route: route.fulfill(json=overrides))
    radio.open(KRAKOW, MINSK)
    radio.play_favorite("Unistar")
    expect(radio.place).to_have_text("My region, My country")
    radio.play_favorite("Radio Kraków")
    expect(radio.place).to_have_text("My city, Poland")


@pytest.mark.parametrize("file", ["cities.json", "overrides.json"])
def test_the_files_of_places_have_the_right_form(file):
    data = json.loads((PLACES / file).read_text("utf-8"))
    for city in data if file == "cities.json" else data["cities"]:
        assert len(city["country"]) == 2 and city["country"].isupper(), city
        assert city["terms"] and city["names"]["en"], city
