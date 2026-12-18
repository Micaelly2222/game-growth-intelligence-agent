import logging
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from game_growth.models import Game
from game_growth.steam import HostPaused, SteamClient, SteamError
from game_growth.storage import Storage

log = logging.getLogger(__name__)


@dataclass
class RunSummary:
    found: int = 0
    saved: int = 0
    reused: int = 0
    skipped: int = 0
    failed: int = 0


def collect(
    client: SteamClient,
    storage: Storage,
    limit: int,
    now: datetime,
    max_age: timedelta = timedelta(hours=20),
) -> RunSummary:
    """Coleta os próximos lançamentos. Erro em um jogo não derruba a rodada."""
    app_ids = client.coming_soon_ids(limit)
    summary = RunSummary(found=len(app_ids))

    for app_id in app_ids:
        if storage.is_fresh(app_id, now, max_age):
            summary.reused += 1
            continue
        try:
            game = client.game(app_id)
        except SteamError as exc:
            log.error("jogo %s ficou de fora: %s", app_id, exc)
            summary.failed += 1
            continue
        if game is None:
            summary.skipped += 1
            continue
        try:
            game = replace(game, followers=client.followers(app_id))
        except HostPaused:
            pass
        except SteamError as exc:
            log.warning("sem seguidores para %s: %s", app_id, exc)
        storage.save(game, now)
        summary.saved += 1

    storage.log_run(now, **vars(summary))
    return summary


def collect_documents(client: SteamClient, storage: Storage, games: list[Game]) -> tuple[int, int]:
    """Busca os textos de cada jogo. Se falhar, os textos antigos continuam no banco."""
    saved = failed = 0
    for game in games:
        try:
            documents = client.documents(game)
        except SteamError as exc:
            log.error("textos de %s ficaram de fora: %s", game.app_id, exc)
            failed += 1
            continue
        storage.replace_documents(game.app_id, documents)
        saved += len(documents)
    return saved, failed
