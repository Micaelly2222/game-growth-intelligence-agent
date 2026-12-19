import json
from datetime import date, datetime

import pytest

from game_growth.parsing import parse_release_date
from game_growth.profile import Profile
from game_growth.scoring import PROFILE_WEIGHTS, score_game
from game_growth.storage import Storage

TODAY = date(2026, 12, 19)
PROFILE = Profile(5, 45, 20, 5_000, frozenset({"Platformer", "Funny", "Retro"}))


def points(game, name):
    score = score_game(game, TODAY, PROFILE)
    return next(c.points for c in score.components if c.name == name)


def test_weights_add_up_to_100():
    assert sum(PROFILE_WEIGHTS.values()) == 100


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("Jan 10, 2027", 30), ("Dec 20, 2026", 12), ("Mar 1, 2027", 12), ("2027", 6)],
)
def test_client_window(make_game, raw, expected):
    assert points(make_game(release=parse_release_date(raw)), "timing") == expected


@pytest.mark.parametrize(("followers", "expected"), [(5, 8), (24, 20), (5_000, 20), (12_000, 6)])
def test_small_studios_are_welcome(make_game, followers, expected):
    assert points(make_game(followers=followers), "traction") == expected


@pytest.mark.parametrize(
    ("tags", "expected"),
    [((), 6), (("Funny",), 9), (("Funny", "Retro"), 12), (("Funny", "Retro", "Platformer"), 15)],
)
def test_reference_games_add_points_but_exclude_nothing(make_game, tags, expected):
    assert points(make_game(tags=tags), "fit") == expected


def test_profile_file(tmp_path):
    path = tmp_path / "client.json"
    path.write_text(
        json.dumps(
            {
                "release_in_days": [5, 45],
                "followers": [20, 5000],
                "reference_games": {"A": ["Retro"], "B": ["Funny", "Platformer"]},
            }
        ),
        encoding="utf-8",
    )
    assert Profile.load(path) == PROFILE


def test_invalid_window_is_refused():
    with pytest.raises(ValueError):
        Profile(40, 10, 0, 10)


def test_tags_and_image_survive_the_database(make_game):
    storage = Storage(":memory:")
    game = make_game(tags=("Funny", "Retro"), image="https://example.com/a.jpg")
    storage.save(game, datetime(2026, 12, 19))
    assert storage.games() == [game]
