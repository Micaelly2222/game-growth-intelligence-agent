import httpx
import pytest

from game_growth.steam import HostPaused, SteamClient, SteamError


def client_for(handler, sleeps=None, **options):
    sleeps = [] if sleeps is None else sleeps
    http = httpx.Client(transport=httpx.MockTransport(handler))
    return SteamClient(http=http, sleep=sleeps.append, **({"interval": 0} | options))


def test_retries_after_rate_limit_and_respects_header():
    answers = iter(
        [
            httpx.Response(429, headers={"Retry-After": "30"}),
            httpx.Response(200, json={"7": {"success": False}}),
        ]
    )
    sleeps = []
    assert client_for(lambda r: next(answers), sleeps).game(7) is None
    assert sleeps == [30.0]


def test_gives_up_after_max_attempts():
    calls = []

    def handler(request):
        calls.append(request)
        raise httpx.ConnectError("sem rede")

    with pytest.raises(SteamError, match="ConnectError"):
        client_for(handler, max_attempts=3).game(7)
    assert len(calls) == 3


def test_does_not_retry_permanent_error():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(403)

    with pytest.raises(SteamError, match="403"):
        client_for(handler).game(7)
    assert len(calls) == 1


def test_html_instead_of_json_is_an_error():
    with pytest.raises(SteamError, match="JSON"):
        client_for(lambda r: httpx.Response(200, text="<html>")).game(7)


def test_waits_between_calls():
    sleeps = []
    ticks = iter([100.0, 100.5, 102.0])
    client = client_for(
        lambda r: httpx.Response(200, json={}), sleeps, interval=2.0, clock=lambda: next(ticks)
    )
    client.game(1)
    client.game(2)
    assert sleeps == [1.5]


def test_search_goes_through_pages_until_limit():
    def handler(request):
        start = int(request.url.params["start"])
        rows = "".join(
            f'<a class="search_result_row" data-ds-appid="{i}"></a>'
            for i in range(start + 1, start + 51)
        )
        return httpx.Response(200, json={"total_count": 500, "results_html": rows})

    assert client_for(handler).coming_soon_ids(70) == list(range(1, 71))


def test_search_stops_on_empty_page():
    empty = httpx.Response(200, json={"total_count": 500, "results_html": ""})
    assert client_for(lambda r: empty).coming_soon_ids(70) == []


def test_rate_limited_host_is_paused_without_affecting_others():
    calls = []

    def handler(request):
        calls.append(request.url.host)
        if request.url.host == "steamcommunity.com":
            return httpx.Response(429)
        return httpx.Response(200, json={})

    client = client_for(handler, max_attempts=2)
    with pytest.raises(SteamError):
        client.followers(1)
    with pytest.raises(HostPaused):
        client.followers(2)
    assert client.game(2) is None
    assert calls.count("steamcommunity.com") == 2


def row(app_id, name, reviews=0):
    tip = f"Positive<br>90% of the {reviews:,} user reviews for this game are positive."
    summary = f'<span class="search_review_summary" data-tooltip-html="{tip}"></span>'
    return (
        f'<a class="search_result_row" data-ds-appid="{app_id}" data-ds-tagids="[5,6,7,8,9]">'
        f'<span class="title">{name}</span>{summary if reviews else ""}</a>'
    ).replace("Positive<br>", "Positive&lt;br&gt;")


def test_documents_use_reviews_of_similar_released_games(make_game):
    searches = []

    def handler(request):
        path, params = request.url.path, request.url.params
        if "appdetails" in path:
            data = {"type": "game", "name": "Teste", "about_the_game": "<p>Push boxes.</p>"}
            return httpx.Response(200, json={"10": {"success": True, "data": data}})
        if "GetNewsForApp" in path:
            return httpx.Response(200, json={"appnews": {"newsitems": []}})
        if "search" in path:
            searches.append(params.get("tags"))
            rows = [row(10, "Jogo Teste")]
            if "tags" in params:
                rows += [row(20, "Upcoming"), row(30, "Tiny", 5), row(40, "Similar", 1250)]
            return httpx.Response(200, json={"results_html": "".join(rows)})
        review = {"recommendationid": "1", "review": "Too short for the price. " * 5}
        return httpx.Response(200, json={"response": {"reviews": [review]}})

    documents = client_for(handler).documents(make_game())
    assert [d.doc_id for d in documents] == ["store-10", "similar-10-1"]
    assert "similar game Similar" in documents[1].title
    assert searches == [None, "5,6,7,8"]


def test_search_gives_the_tags_and_ignores_repeated_games():
    row = (
        '<a class="search_result_row" data-ds-appid="7" data-ds-tagids="[1, 2, 99]">'
        '<span class="title">Jogo</span></a>'
    )

    def handler(request):
        if "search" in request.url.path:
            return httpx.Response(200, json={"results_html": row * 2, "total_count": 2})
        if "tagdata" in request.url.path:
            names = [{"tagid": 1, "name": "Funny"}, {"tagid": 2, "name": "Retro"}]
            return httpx.Response(200, json=names)
        data = {"type": "game", "name": "Jogo"}
        return httpx.Response(200, json={"7": {"success": True, "data": data}})

    client = client_for(handler)
    assert client.coming_soon_ids(5) == [7]
    assert client.game(7).tags == ("Funny", "Retro")
