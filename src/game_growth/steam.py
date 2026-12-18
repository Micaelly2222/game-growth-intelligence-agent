import logging
import time
from collections.abc import Callable

import httpx

from game_growth.documents import Document, news_documents, similar_review_documents, store_document
from game_growth.models import Game
from game_growth.parsing import SearchRow, parse_followers, parse_game, parse_rows, parse_search

log = logging.getLogger(__name__)

STORE = "https://store.steampowered.com"
COMMUNITY = "https://steamcommunity.com"
API = "https://api.steampowered.com"
RETRY_STATUS = {429, 500, 502, 503, 504}
PAGE_SIZE = 50
MIN_REVIEWS = 20


class SteamError(RuntimeError):
    pass


class HostPaused(SteamError):
    """O site pediu para parar. Não adianta insistir nele nesta rodada."""


class SteamClient:
    """Acesso às páginas públicas da Steam, com intervalo entre chamadas e novas tentativas."""

    def __init__(
        self,
        http: httpx.Client | None = None,
        interval: float = 1.6,
        max_attempts: int = 4,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ):
        self._http = http or httpx.Client(
            timeout=20, headers={"User-Agent": "game-growth/0.1 (portfolio project)"}
        )
        self._interval = interval
        self._max_attempts = max_attempts
        self._sleep = sleep
        self._clock = clock
        self._last_call: float | None = None
        self._paused_hosts: set[str] = set()

    def coming_soon_ids(self, limit: int) -> list[int]:
        ids: list[int] = []
        start = 0
        while len(ids) < limit:
            response = self._get(
                f"{STORE}/search/results/",
                {
                    "query": "",
                    "start": start,
                    "count": PAGE_SIZE,
                    "filter": "popularcomingsoon",
                    "category1": 998,
                    "cc": "us",
                    "l": "english",
                    "infinite": 1,
                },
            )
            payload = self._json(response)
            page = parse_search(payload)
            if not page:
                break
            ids.extend(i for i in page if i not in ids)
            start += PAGE_SIZE
            if start >= payload.get("total_count", 0):
                break
        return ids[:limit]

    def game(self, app_id: int) -> Game | None:
        response = self._get(
            f"{STORE}/api/appdetails", {"appids": app_id, "cc": "us", "l": "english"}
        )
        return parse_game(app_id, self._json(response))

    def followers(self, app_id: int) -> int | None:
        response = self._get(f"{COMMUNITY}/games/{app_id}/memberslistxml/", {"xml": 1})
        return parse_followers(response.text)

    def documents(self, game: Game, max_news: int = 8, max_reviews: int = 12) -> list[Document]:
        """Página da loja e notícias do jogo, mais análises de jogos parecidos já lançados.

        Antes do lançamento a Steam não devolve análises, nem as da demo.
        """
        app_id = game.app_id
        payload = self._json(
            self._get(f"{STORE}/api/appdetails", {"appids": app_id, "cc": "us", "l": "english"})
        )
        data = (payload.get(str(app_id)) or {}).get("data")
        if not data:
            return []
        store = store_document(app_id, data)
        documents = [store] if store else []

        news = self._get(
            f"{API}/ISteamNews/GetNewsForApp/v2/",
            {"appid": app_id, "count": max_news, "feeds": "steam_community_announcements"},
        )
        documents += news_documents(app_id, self._json(news))

        for similar in self.similar_released(game):
            reviews = self._get(
                f"{API}/IUserReviewsService/GetAppReviews/v1/",
                {
                    "appid": similar.app_id,
                    "num_per_page": 100,
                    "language": "english",
                },
            )
            # A API ignora o filtro de análises negativas, então ele é feito aqui.
            documents += similar_review_documents(
                app_id, similar.app_id, similar.name, self._json(reviews)
            )[:max_reviews]
        return documents

    def similar_released(self, game: Game, count: int = 3) -> list[SearchRow]:
        """Jogos com as mesmas quatro etiquetas principais e um mínimo de análises."""
        own = next((r for r in self._search(term=game.name) if r.app_id == game.app_id), None)
        if own is None or not own.tag_ids:
            return []
        rows = self._search(tags=",".join(str(t) for t in own.tag_ids[:4]))
        released = [r for r in rows if r.app_id != game.app_id and r.reviews >= MIN_REVIEWS]
        return released[:count]

    def _search(self, **filters: str) -> list[SearchRow]:
        params = {"query": "", "start": 0, "count": PAGE_SIZE, "category1": 998}
        params |= {"cc": "us", "l": "english", "infinite": 1, **filters}
        return parse_rows(self._json(self._get(f"{STORE}/search/results/", params)))

    def _get(self, url: str, params: dict) -> httpx.Response:
        host = httpx.URL(url).host
        if host in self._paused_hosts:
            raise HostPaused(f"{host} em pausa por excesso de chamadas")
        error, status = "sem resposta", None
        for attempt in range(1, self._max_attempts + 1):
            self._wait_turn()
            retry_after = status = None
            try:
                response = self._http.get(url, params=params)
            except httpx.TransportError as exc:
                error = type(exc).__name__
            else:
                if response.status_code == 200:
                    return response
                status = response.status_code
                error = f"HTTP {status}"
                if status not in RETRY_STATUS:
                    break
                retry_after = response.headers.get("Retry-After")
            if attempt < self._max_attempts:
                wait = 2.0**attempt
                if retry_after and retry_after.isdigit():
                    wait = max(wait, float(retry_after))
                log.warning("%s em %s, nova tentativa em %.0fs", error, url, wait)
                self._sleep(wait)
        if status == 429:
            self._paused_hosts.add(host)
            log.warning("%s em pausa até o fim da rodada", host)
        raise SteamError(f"{error} em {url}")

    def _wait_turn(self) -> None:
        if self._last_call is not None:
            remaining = self._interval - (self._clock() - self._last_call)
            if remaining > 0:
                self._sleep(remaining)
        self._last_call = self._clock()

    @staticmethod
    def _json(response: httpx.Response) -> dict:
        try:
            payload = response.json()
        except ValueError as exc:
            raise SteamError(f"resposta não é JSON em {response.url}") from exc
        return payload if isinstance(payload, dict) else {}
