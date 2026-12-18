import pytest

from game_growth.models import Game
from game_growth.parsing import parse_release_date


@pytest.fixture
def make_game():
    def build(**changes):
        values = {
            "app_id": 10,
            "name": "Jogo Teste",
            "short_description": "Um jogo",
            "coming_soon": True,
            "release": parse_release_date("Feb 1, 2027"),
            "has_demo": True,
            "trailers": 2,
            "screenshots": 8,
            "genres": ("Action",),
            "followers": 500,
        }
        return Game(**(values | changes))

    return build
