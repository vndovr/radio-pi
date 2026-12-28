import pytest
from playwright.sync_api import expect

from app import main, settings
from fakes import make_station

JAZZ = make_station("jazz", "Jazz FM")


def browser_volume(radio) -> float:
    return radio.page.evaluate("document.querySelector('#audio').volume")


def play_on_device(radio) -> None:
    radio.open(JAZZ)
    radio.play_favorite("Jazz FM")
    radio.on_device.click()
    radio.expect_player("Jazz FM", "Playing on device")


def test_the_browser_keeps_its_volume(radio):
    radio.open()
    expect(radio.slider).to_have_value("100")
    radio.slider.fill("30")
    assert browser_volume(radio) == pytest.approx(0.3)

    radio.reload()
    expect(radio.slider).to_have_value("30")
    assert browser_volume(radio) == pytest.approx(0.3)
    assert settings.load_volume() == 100  # The device has its own level.


def test_the_button_mutes_and_brings_the_level_back(radio):
    radio.open()
    radio.slider.fill("30")
    radio.mute.click()
    expect(radio.mute).to_have_attribute("aria-pressed", "true")
    assert browser_volume(radio) == 0
    radio.mute.click()
    expect(radio.slider).to_have_value("30")
    assert browser_volume(radio) == pytest.approx(0.3)


@pytest.mark.parametrize("stored", ["loud", "-5", "250", ""])
def test_a_damaged_stored_volume_is_ignored(radio, stored):
    radio.page.add_init_script(f"localStorage.setItem('radio-pi-volume', '{stored}')")
    radio.open()
    expect(radio.slider).to_have_value("100")


def test_changes_the_volume_of_the_device(radio):
    play_on_device(radio)
    with radio.page.expect_response("**/api/player/pi/volume"):
        radio.slider.fill("40")
    assert main.pi_player.status().volume == 40
    assert settings.load_volume() == 40
    assert browser_volume(radio) == 1


def test_the_last_of_many_quick_changes_wins(radio):
    play_on_device(radio)
    with radio.page.expect_response(
        lambda response: response.url.endswith("/volume") and response.request.post_data_json == {"volume": 7}
    ):
        for level in range(90, 6, -1):
            radio.slider.fill(str(level))
    assert main.pi_player.status().volume == 7


def test_shows_a_level_set_on_another_page(radio):
    play_on_device(radio)
    main.pi_player.set_volume(15)
    radio.ask_device()
    expect(radio.slider).to_have_value("15")
