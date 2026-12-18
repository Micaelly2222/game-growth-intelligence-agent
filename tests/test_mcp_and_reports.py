import asyncio
from datetime import UTC, date, datetime

import pytest
from mcp import Client

from game_growth.documents import Document, split
from game_growth.mcp_server import build_server
from game_growth.reports import ReportStore
from game_growth.retrieval import SearchIndex
from tests.fakes import WordEmbedder

NOW = datetime(2026, 12, 18, 12, tzinfo=UTC)


def test_mcp_tools_are_read_only_and_answer(make_game):
    chunks = split(Document("store-10", 10, "store", "Page", "https://x", "Throw the cat."))
    server = build_server([make_game()], SearchIndex(chunks, WordEmbedder()), date(2026, 12, 18))

    async def scenario():
        async with Client(server) as client:
            tools = (await client.list_tools()).tools
            found = await client.call_tool("search_sources", {"app_id": 10, "query": "cat"})
            top = await client.call_tool("list_opportunities", {"limit": 5})
            missing = await client.call_tool("get_game", {"app_id": 99})
            return tools, found, top, missing

    tools, found, top, missing = asyncio.run(scenario())
    assert {t.name for t in tools} == {"list_opportunities", "get_game", "search_sources"}
    assert all(t.annotations.read_only_hint for t in tools)
    assert "Throw the cat" in found.content[0].text
    assert "Jogo Teste" in top.content[0].text
    assert missing.is_error
    assert "99 was not collected" in missing.content[0].text


def test_report_starts_as_draft_and_needs_a_person(tmp_path):
    store = ReportStore(tmp_path / "reports")
    store.save({"app_id": 10, "name": "ゲーム"}, NOW)
    assert store.load(10)["status"] == "draft"
    with pytest.raises(ValueError):
        store.approve(10, "  ")
    assert store.approve(10, "Ana")["status"] == "approved"
    assert store.all()[0]["reviewed_by"] == "Ana"


def test_new_analysis_goes_back_to_draft(tmp_path):
    store = ReportStore(tmp_path)
    store.save({"app_id": 10, "name": "A"}, NOW)
    store.approve(10, "Ana")
    store.save({"app_id": 10, "name": "A"}, NOW)
    assert (store.load(10)["status"], store.load(10)["reviewed_by"]) == ("draft", None)
