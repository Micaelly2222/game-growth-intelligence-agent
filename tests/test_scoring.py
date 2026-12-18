from datetime import date

import pytest

from game_growth.cli import ranking
from game_growth.parsing import parse_release_date
from game_growth.scoring import WEIGHTS, score_game

TODAY = date(2026, 12, 18)


def points(game, name):
    return next(c.points for c in score_game(game, TODAY).components if c.name == name)


def test_weights_add_up_to_100():
    assert sum(WEIGHTS.values()) == 100


def test_ideal_game_gets_full_score(make_game):
    assert score_game(make_game(), TODAY).total == 100


def test_weak_game_still_explains_every_point(make_game):
    game = make_game(
        release=parse_release_date("Coming soon"),
        has_demo=False,
        trailers=0,
        screenshots=0,
        genres=("Strategy",),
        followers=3,
    )
    score = score_game(game, TODAY)
    assert score.total == pytest.approx(sum(c.points for c in score.components))
    assert score.total < 25
    assert all(c.reason for c in score.components)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Dec 18, 2026", 12),
        ("Jan 1, 2027", 30),
        ("Mar 18, 2027", 30),
        ("Mar 19, 2027", 21),
        ("Dec 17, 2026", 6),
        ("December 2026", 12),  # o mês ainda não acabou, então a data não passou
        ("November 2026", 6),
        ("January 2027", 30),
        ("2026", 12),
        ("Q3 2026", 6),
    ],
)
def test_timing_window(make_game, raw, expected):
    assert points(make_game(release=parse_release_date(raw)), "timing") == expected


@pytest.mark.parametrize(
    ("followers", "expected"),
    [(None, 4.5), (49, 6), (50, 15), (5_000, 15), (5_001, 7.5), (20_001, 1.5)],
)
def test_traction_bands(make_game, followers, expected):
    assert points(make_game(followers=followers), "traction") == expected


def test_ranking_leaves_out_adult_and_released_games(make_game):
    games = [
        make_game(app_id=1, has_demo=False),
        make_game(app_id=2, descriptor_ids=(3,)),
        make_game(app_id=3, coming_soon=False),
        make_game(app_id=4),
    ]
    assert [g.app_id for g, _ in ranking(games, TODAY)] == [4, 1]
