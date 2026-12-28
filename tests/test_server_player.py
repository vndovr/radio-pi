import time

import pytest
from fastapi.testclient import TestClient

from app import main, player
from fakes import make_station

JAZZ = make_station("jazz", "Jazz FM")
ROCK = make_station("rock", "Rock FM")


def start(client, station):
    return client.post("/api/player/pi/start", json=station.model_dump())


def wait_until_stopped(client) -> dict:
    deadline = time.monotonic() + 5
    while (status := client.get("/api/player/pi").json())["playing"]:
        assert time.monotonic() < deadline, "mpv is still running"
        time.sleep(0.02)
    return status


def test_nothing_plays_at_first(client):
    assert client.get("/api/player/pi").json() == {
        "available": True, "playing": False, "failed": False, "station": None, "volume": 100,
    }


def test_plays_and_stops(client):
    status = start(client, JAZZ).json()
    assert (status["playing"], status["station"]) == (True, JAZZ.model_dump())

    status = client.post("/api/player/pi/stop").json()
    assert (status["playing"], status["failed"], status["station"]) == (False, False, None)


def test_a_new_station_replaces_the_old_one(client, mpv):
    start(client, JAZZ)
    client.post("/api/player/pi/volume", json={"volume": 50})  # Returns when mpv is up.
    first = main.pi_player._process
    assert start(client, ROCK).json()["station"]["id"] == "rock"
    assert first.poll() is not None
    client.post("/api/player/pi/volume", json={"volume": 60})
    assert [arguments[-1] for arguments in mpv.starts] == [JAZZ.stream_url, ROCK.stream_url]


def test_reports_a_stream_that_broke(client):
    start(client, make_station("broken", "Broken FM"))
    status = wait_until_stopped(client)
    assert (status["failed"], status["station"]) == (True, None)
    # The next station starts clean.
    assert start(client, JAZZ).json()["failed"] is False


def test_a_stream_that_ended_is_not_a_failure(client):
    start(client, make_station("ending", "Ending FM"))
    assert wait_until_stopped(client)["failed"] is False


def test_changes_the_volume_while_playing(client, mpv):
    start(client, JAZZ)
    # Sent at once, while mpv is still starting.
    assert client.post("/api/player/pi/volume", json={"volume": 40}).json()["volume"] == 40
    assert mpv.commands == [["set_property", "volume", 40]]


def test_the_next_station_starts_at_the_chosen_volume(client, mpv):
    client.post("/api/player/pi/volume", json={"volume": 25})
    start(client, JAZZ)
    client.post("/api/player/pi/volume", json={"volume": 30})  # Returns when mpv is up.
    assert "--volume=25" in mpv.starts[0]


@pytest.mark.parametrize("volume", [-1, 101, "loud", None])
def test_refuses_a_bad_volume(client, volume):
    assert client.post("/api/player/pi/volume", json={"volume": volume}).status_code == 422
    assert client.get("/api/player/pi").json()["volume"] == 100


def test_refuses_a_local_file(client, mpv):
    response = start(client, JAZZ.model_copy(update={"stream_url": "file:///etc/passwd"}))
    assert (response.status_code, response.json()) == (422, {"detail": "invalid_stream"})
    assert client.get("/api/player/pi").json()["playing"] is False
    assert mpv.starts == []


def test_an_address_is_never_read_as_an_option(client, mpv):
    start(client, JAZZ)
    client.post("/api/player/pi/volume", json={"volume": 30})  # Returns when mpv is up.
    assert mpv.starts[0][-2:] == ["--", JAZZ.stream_url]


def test_says_when_sound_on_the_device_is_off(client, monkeypatch):
    monkeypatch.setattr(player, "PI_AUDIO_ENABLED", False)
    response = start(client, JAZZ)
    assert (response.status_code, response.json()) == (503, {"detail": "device_off"})
    assert client.get("/api/player/pi").json()["available"] is False


def test_says_when_mpv_is_missing(client, monkeypatch, tmp_path):
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    response = start(client, JAZZ)
    assert (response.status_code, response.json()) == (503, {"detail": "mpv_missing"})
    assert client.get("/api/player/pi").json()["playing"] is False


def test_playback_ends_with_the_app(mpv):
    with TestClient(main.app) as client:
        start(client, JAZZ)
        process = main.pi_player._process
    assert process.poll() is not None
