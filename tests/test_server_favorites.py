import sqlite3

import pytest
from fastapi.testclient import TestClient

from app import database, favorites, main
from fakes import make_row, make_station

JAZZ = make_station("jazz", "Jazz FM", country="Poland", country_code="PL", region="PL-14", bitrate=128)


def test_saves_and_deletes_a_station(client):
    assert client.post("/api/stations", json=JAZZ.model_dump()).status_code == 201
    assert client.get("/api/stations").json() == [JAZZ.model_dump()]

    assert client.delete("/api/stations/jazz").status_code == 204
    assert client.get("/api/stations").json() == []


def test_saving_again_updates_the_station(client):
    client.post("/api/stations", json=JAZZ.model_dump())
    changed = JAZZ.model_copy(update={"name": "Jazz Radio", "bitrate": 320})
    client.post("/api/stations", json=changed.model_dump())
    assert client.get("/api/stations").json() == [changed.model_dump()]


def test_deleting_an_unknown_station_is_harmless(client):
    client.post("/api/stations", json=JAZZ.model_dump())
    assert client.delete("/api/stations/other").status_code == 204
    assert len(client.get("/api/stations").json()) == 1


def test_sorts_by_name_with_unnamed_stations_last():
    for station_id, name in [("1", ""), ("2", "beta"), ("3", "Gamma"), ("4", "Alpha")]:
        favorites.save(make_station(station_id, name))
    assert [station.name for station in favorites.list_all()] == ["Alpha", "beta", "Gamma", ""]


@pytest.mark.parametrize("stream_url", ["file:///etc/passwd", "/etc/passwd", "http://", "http://[", "ftp://radio.test/"])
def test_refuses_a_stream_that_is_not_http(client, stream_url):
    response = client.post("/api/stations", json={**JAZZ.model_dump(), "stream_url": stream_url})
    assert (response.status_code, response.json()) == (422, {"detail": "invalid_stream"})
    assert client.get("/api/stations").json() == []


def test_text_from_the_directory_is_not_run_as_sql(client):
    station = make_station("x'; DROP TABLE stations; --", "Robert'); DROP TABLE stations; --")
    client.post("/api/stations", json=station.model_dump())
    assert client.get("/api/stations").json() == [station.model_dump()]


def test_favorites_and_volume_survive_a_restart():
    with TestClient(main.app) as client:
        client.post("/api/stations", json=JAZZ.model_dump())
        client.post("/api/player/pi/volume", json={"volume": 35})
    with TestClient(main.app) as client:
        main.pi_player.set_volume(100)  # Forget what this process remembers.
    with TestClient(main.app) as client:
        assert [station["id"] for station in client.get("/api/stations").json()] == ["jazz"]
        assert client.get("/api/player/pi").json()["volume"] == 35


def test_updates_a_database_of_an_older_version(tmp_path, monkeypatch, radio_browser):
    path = tmp_path / "old.db"
    old = sqlite3.connect(path)
    old.execute(
        "CREATE TABLE stations (id TEXT PRIMARY KEY, name TEXT NOT NULL, stream_url TEXT NOT NULL, "
        "homepage TEXT NOT NULL DEFAULT '', country TEXT NOT NULL DEFAULT '', tags TEXT NOT NULL DEFAULT '', "
        "favicon TEXT NOT NULL DEFAULT '', codec TEXT NOT NULL DEFAULT '', bitrate INTEGER NOT NULL DEFAULT 0, "
        "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"
    )
    old.execute("INSERT INTO stations (id, name, stream_url) VALUES ('jazz', 'Jazz FM', 'http://radio.test/jazz')")
    old.commit()
    old.close()
    monkeypatch.setattr(database, "DB_PATH", path)
    radio_browser.rows = [make_row("jazz", "Jazz FM", iso_3166_2="PL-14", countrycode="pl")]

    database.initialize()
    favorites.add_places()

    [station] = favorites.list_all()
    assert (station.name, station.region, station.country_code) == ("Jazz FM", "PL-14", "PL")


def test_places_wait_when_the_directory_is_down(radio_browser):
    favorites.save(make_station("jazz", "Jazz FM"))
    radio_browser.down = True
    favorites.add_places()
    assert favorites.list_all() == [make_station("jazz", "Jazz FM")]


def test_a_failed_change_is_rolled_back():
    favorites.save(JAZZ)
    with pytest.raises(RuntimeError), database.connect() as connection:
        connection.execute("DELETE FROM stations")
        raise RuntimeError
    assert favorites.list_all() == [JAZZ]
