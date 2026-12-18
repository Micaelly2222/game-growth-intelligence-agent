from datetime import UTC, date, datetime, timedelta

import pytest

from game_growth.collect import collect, collect_documents
from game_growth.documents import Document
from game_growth.steam import SteamError
from game_growth.storage import Storage

NOW = datetime(2026, 12, 18, 12, tzinfo=UTC)


@pytest.fixture
def storage():
    db = Storage(":memory:")
    yield db
    db.close()


def test_saved_game_comes_back_equal(storage, make_game):
    game = make_game(name="ゲーム", developers=("Estúdio É",), descriptor_ids=(2, 5))
    storage.save(game, NOW)
    assert storage.games() == [game]


def test_history_keeps_one_row_per_day(storage, make_game):
    storage.save(make_game(followers=100), NOW)
    storage.save(make_game(followers=110), NOW + timedelta(hours=1))
    storage.save(make_game(followers=150), NOW + timedelta(days=1))
    assert storage.follower_history(10) == [
        (date(2026, 12, 18), 110),
        (date(2026, 12, 19), 150),
    ]


class FakeSteam:
    def __init__(self, make_game):
        self.make_game = make_game
        self.requested = []

    def coming_soon_ids(self, limit):
        return [1, 2, 3, 4][:limit]

    def game(self, app_id):
        self.requested.append(app_id)
        if app_id == 2:
            raise SteamError("HTTP 500")
        return None if app_id == 3 else self.make_game(app_id=app_id)

    def followers(self, app_id):
        if app_id == 4:
            raise SteamError("HTTP 503")
        return 321


def test_one_failure_does_not_stop_the_run(storage, make_game):
    summary = collect(FakeSteam(make_game), storage, 4, NOW)
    assert vars(summary) == {"found": 4, "saved": 2, "reused": 0, "skipped": 1, "failed": 1}
    assert {g.app_id: g.followers for g in storage.games()} == {1: 321, 4: 500}


def test_recent_games_are_not_requested_again(storage, make_game):
    collect(FakeSteam(make_game), storage, 1, NOW)

    same_day = FakeSteam(make_game)
    assert collect(same_day, storage, 1, NOW + timedelta(hours=2)).reused == 1
    assert same_day.requested == []

    next_day = FakeSteam(make_game)
    assert collect(next_day, storage, 1, NOW + timedelta(days=1)).saved == 1


def test_missing_followers_do_not_erase_known_total(storage, make_game):
    storage.save(make_game(followers=900), NOW)
    storage.save(make_game(followers=None), NOW + timedelta(days=1))
    assert storage.games()[0].followers == 900
    assert storage.follower_history(10)[-1] == (date(2026, 12, 19), None)


def test_failed_texts_keep_the_previous_ones(storage, make_game):
    game = make_game()
    storage.save(game, NOW)
    old = Document("store-10", 10, "store", "Loja", "https://exemplo", "Texto antigo")
    storage.replace_documents(10, [old])

    class Broken:
        def documents(self, game):
            raise SteamError("HTTP 500")

    assert collect_documents(Broken(), storage, [game]) == (0, 1)
    assert storage.documents() == [old]
