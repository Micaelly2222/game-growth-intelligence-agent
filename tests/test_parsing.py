from datetime import date

import pytest

from game_growth.parsing import parse_followers, parse_game, parse_release_date, parse_search


@pytest.mark.parametrize(
    ("raw", "precision", "earliest"),
    [
        ("Dec 18, 2026", "day", date(2026, 12, 18)),
        ("18 Dec, 2026", "day", date(2026, 12, 18)),
        ("January 2027", "month", date(2027, 1, 1)),
        ("Q3 2027", "quarter", date(2027, 7, 1)),
        ("2027", "year", date(2027, 1, 1)),
        ("Coming soon", "unknown", None),
        ("To be announced", "unknown", None),
        ("", "unknown", None),
    ],
)
def test_release_date(raw, precision, earliest):
    release = parse_release_date(raw)
    assert (release.precision, release.earliest) == (precision, earliest)


def test_search_skips_bundles_and_repeated_games():
    html = """
    <a class="search_result_row" data-ds-appid="11"></a>
    <a class="search_result_row" data-ds-appid="22,33"></a>
    <a class="search_result_row" data-ds-bundleid="9"></a>
    <a class="search_result_row" data-ds-appid="11"></a>
    <a class="search_result_row" data-ds-appid="44"></a>
    """
    assert parse_search({"results_html": html}) == [11, 44]


def test_game_with_missing_optional_fields():
    payload = {"7": {"success": True, "data": {"type": "game", "name": "Mínimo"}}}
    game = parse_game(7, payload)
    assert game.name == "Mínimo"
    assert (game.has_demo, game.trailers, game.genres) == (False, 0, ())


@pytest.mark.parametrize(
    "payload",
    [
        None,
        {},
        {"7": {"success": False}},
        {"7": {"success": True, "data": {"type": "dlc", "name": "Extra"}}},
    ],
)
def test_game_unavailable(payload):
    assert parse_game(7, payload) is None


def test_followers_uses_group_total():
    xml = """<memberList><groupDetails><memberCount>7</memberCount></groupDetails>
    <memberCount>8</memberCount><members><steamID64>1</steamID64></members></memberList>"""
    assert parse_followers(xml) == 8


@pytest.mark.parametrize("text", ["<html>erro", "<memberList></memberList>", ""])
def test_followers_unavailable(text):
    assert parse_followers(text) is None
