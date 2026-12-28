import pytest

from app import cities
from fakes import make_row


def names(response) -> list[str]:
    assert response.status_code == 200
    return [station["name"] for station in response.json()]


def test_finds_by_name_region_and_country(client, radio_browser):
    radio_browser.rows = [
        make_row("1", "Radio Bremen", country="Germany", countrycode="DE"),
        make_row("2", "Hansawelle", state="Bremen", country="Germany", countrycode="DE"),
        make_row("3", "Elsewhere", state="Texas", country="Bremenland", countrycode="US"),
        make_row("4", "Unrelated", state="Paris", country="France", countrycode="FR"),
    ]
    found = names(client.get("/api/search", params={"q": "Bremen"}))
    assert sorted(found) == ["Elsewhere", "Hansawelle", "Radio Bremen"]


def test_a_country_code_replaces_the_country_name(client, radio_browser):
    radio_browser.rows = [make_row("1", "Tok FM", country="Poland", countrycode="PL")]
    assert names(client.get("/api/search", params={"q": "Польша", "country_code": "pl"})) == ["Tok FM"]


@pytest.mark.parametrize("query", ["Krakow", "Kraków", "KRAKAU", "Краков", "Краків"])
def test_finds_a_city_by_its_name_in_any_language(client, radio_browser, query):
    radio_browser.rows = [
        make_row("1", "Radio Kraków", countrycode="PL"),
        make_row("2", "Radio Kraków Chicago", countrycode="US"),
    ]
    assert "Radio Kraków" in names(client.get("/api/search", params={"q": query}))


def test_a_translated_city_is_searched_only_in_its_country(client, radio_browser):
    radio_browser.rows = [
        make_row("1", "Radio Kraków", countrycode="PL"),
        make_row("2", "Radio Kraków Chicago", countrycode="US"),
    ]
    assert names(client.get("/api/search", params={"q": "Краков"})) == ["Radio Kraków"]


def test_finds_a_city_from_the_overrides():
    # Ibiza is in overrides.json and not in cities.json.
    assert cities.City("ES", ("Ibiza",)) in cities.find("Ибица")


def test_an_unknown_place_is_not_a_city():
    assert cities.find("Nowhere at all") == []


def test_each_station_is_listed_once(client, radio_browser):
    radio_browser.rows = [make_row("1", "Radio Berlin", state="Berlin", countrycode="DE")]
    assert names(client.get("/api/search", params={"q": "Berlin"})) == ["Radio Berlin"]


def test_many_matches_by_name_do_not_push_out_the_others(client, radio_browser):
    by_name = [make_row(f"n{number}", f"Bremen {number}") for number in range(50)]
    radio_browser.rows = [*by_name, make_row("s", "Hansawelle", state="Bremen")]
    found = names(client.get("/api/search", params={"q": "Bremen"}))
    assert "Hansawelle" in found
    assert len(found) == 30


def test_asks_only_for_stations_that_work(client, radio_browser):
    client.get("/api/search", params={"q": "jazz"})
    assert radio_browser.requests
    assert all(fields["hidebroken"] == "true" for fields in radio_browser.requests)


def test_one_failed_lookup_does_not_spoil_the_search(client, radio_browser):
    radio_browser.rows = [make_row("1", "Jazz FM")]
    radio_browser.broken_fields = {"state"}
    assert names(client.get("/api/search", params={"q": "jazz"})) == ["Jazz FM"]


def test_reports_when_the_directory_is_down(client, radio_browser):
    radio_browser.down = True
    response = client.get("/api/search", params={"q": "jazz"})
    assert (response.status_code, response.json()) == (502, {"detail": "directory_failed"})


def test_nothing_found_is_not_an_error(client):
    assert names(client.get("/api/search", params={"q": "jazz"})) == []


@pytest.mark.parametrize(
    "params",
    [{}, {"q": "a"}, {"q": "   a   "}, {"q": "a" * 101}, {"q": "jazz", "country_code": "POL"}],
)
def test_refuses_a_bad_query(client, radio_browser, params):
    assert client.get("/api/search", params=params).status_code == 422
    assert radio_browser.requests == []


def test_skips_bad_records_and_fills_in_missing_fields(client, radio_browser):
    radio_browser.rows = [
        {"stationuuid": "1", "name": "Jazz without a stream"},
        {"stationuuid": "2", "name": "Jazz with a bad bitrate", "url": "http://radio.test/2", "bitrate": "fast"},
        {"stationuuid": "3", "name": "Jazz", "url": "http://radio.test/3", "countrycode": "de", "tags": None},
    ]
    [station] = client.get("/api/search", params={"q": "jazz"}).json()
    assert station["stream_url"] == "http://radio.test/3"
    assert station["country_code"] == "DE"
    assert station["tags"] == ""
    assert station["bitrate"] == 0
