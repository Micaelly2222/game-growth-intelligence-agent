"""Nota de 0 a 100 para o potencial de divulgação em vídeos curtos.

Os pesos e as faixas são uma hipótese inicial, escrita antes de qualquer validação.
Eles ficam todos aqui para poderem ser comparados com a opinião de quem trabalha na área.
"""

from datetime import date, timedelta

from game_growth.models import Component, Game, ReleaseDate, Score
from game_growth.profile import Profile

WEIGHTS = {"timing": 30, "playable": 20, "genre": 20, "traction": 15, "footage": 15}

# Com perfil de cliente, a semelhança com as referências dele entra no lugar do gênero.
PROFILE_WEIGHTS = {"timing": 30, "playable": 20, "fit": 15, "traction": 20, "footage": 15}

# Gêneros em que a graça do jogo costuma aparecer em poucos segundos de vídeo.
VISUAL_GENRES = {"Action", "Racing", "Sports", "Simulation", "Casual"}

# Códigos da Steam para conteúdo sexual adulto, que as redes de vídeo curto não aceitam.
ADULT_DESCRIPTORS = {3, 4}


def score_game(game: Game, today: date, profile: Profile | None = None) -> Score:
    if ADULT_DESCRIPTORS & set(game.descriptor_ids):
        return Score(0, excluded_reason="adult content")
    if not game.coming_soon:
        return Score(0, excluded_reason="already released")

    if profile:
        weights = PROFILE_WEIGHTS
        parts = {
            "timing": _client_timing(game.release, today, profile),
            "playable": _playable(game),
            "fit": _fit(game, profile),
            "traction": _client_traction(game.followers, profile),
            "footage": _footage(game),
        }
    else:
        weights = WEIGHTS
        parts = {
            "timing": _timing(game.release, today),
            "playable": _playable(game),
            "genre": _genre(game),
            "traction": _traction(game.followers),
            "footage": _footage(game),
        }
    components = tuple(
        Component(name, round(weights[name] * share, 1), weights[name], reason)
        for name, (share, reason) in parts.items()
    )
    return Score(round(sum(c.points for c in components), 1), components)


def _timing(release: ReleaseDate, today: date) -> tuple[float, str]:
    if release.earliest is None:
        return 0.2, "no release date"
    if _period_end(release) < today:
        return 0.2, "announced date has passed"
    if release.precision in ("quarter", "year"):
        return 0.4, f"date still vague ({release.raw})"

    days = (release.earliest - today).days
    if release.precision == "month":
        # Só o mês é conhecido: usa o meio dele como estimativa.
        days = max(days + 15, 0)
    if days < 14:
        return 0.4, f"releases in {days} days, little time for a campaign"
    if days <= 90:
        return 1.0, f"releases in {days} days, good campaign window"
    if days <= 180:
        return 0.7, f"releases in {days} days, early start possible"
    return 0.4, f"releases in {days} days, still far away"


def _client_timing(release: ReleaseDate, today: date, profile: Profile) -> tuple[float, str]:
    if release.precision != "day":
        return 0.2, "no exact release date"
    days = (release.earliest - today).days
    if days < 0:
        return 0.2, "announced date has passed"
    if profile.first_day <= days <= profile.last_day:
        return 1.0, f"releases in {days} days, inside the client's window"
    if days < profile.first_day:
        return 0.4, f"releases in {days} days, little time for a campaign"
    return 0.4, f"releases in {days} days, after the client's window"


def _fit(game: Game, profile: Profile) -> tuple[float, str]:
    """Referência soma pontos, mas nenhum estilo de jogo é descartado por não parecer com ela."""
    common = [tag for tag in game.tags if tag in profile.reference_tags]
    if not common:
        return 0.4, "different style from the reference games"
    share = {1: 0.6, 2: 0.8}.get(len(common), 1.0)
    return share, f"like the reference games ({', '.join(common[:3])})"


def _client_traction(followers: int | None, profile: Profile) -> tuple[float, str]:
    if followers is None:
        return 0.3, "follower count unavailable"
    if followers < profile.min_followers:
        return 0.4, f"{followers} followers, interest not proven yet"
    if followers <= profile.max_followers:
        return 1.0, f"{followers} followers, the studio size the client looks for"
    return 0.3, f"{followers} followers, bigger than the client looks for"


def _period_end(release: ReleaseDate) -> date:
    """Último dia possível dentro do período anunciado."""
    start = release.earliest
    months = {"day": 0, "month": 1, "quarter": 3, "year": 12}[release.precision]
    if months == 0:
        return start
    index = start.month - 1 + months
    return date(start.year + index // 12, index % 12 + 1, 1) - timedelta(days=1)


def _playable(game: Game) -> tuple[float, str]:
    if game.has_demo:
        return 1.0, "has a demo to record and for players to try"
    return 0.0, "no demo on the store page"


def _genre(game: Game) -> tuple[float, str]:
    matches = [g for g in game.genres if g in VISUAL_GENRES]
    if matches:
        return 1.0, f"visual genre ({', '.join(matches)})"
    return 0.4, "genre that needs more explaining on video"


def _traction(followers: int | None) -> tuple[float, str]:
    if followers is None:
        return 0.3, "follower count unavailable"
    if followers < 50:
        return 0.4, f"{followers} followers, interest not proven yet"
    if followers <= 5_000:
        return 1.0, f"{followers} followers, proven interest and room to grow"
    if followers <= 20_000:
        return 0.5, f"{followers} followers, already has good reach"
    return 0.1, f"{followers} followers, probably has a marketing team"


def _footage(game: Game) -> tuple[float, str]:
    share = 0.6 * min(game.trailers, 2) / 2 + 0.4 * min(game.screenshots, 8) / 8
    return share, f"{game.trailers} trailer(s) and {game.screenshots} screenshots"
