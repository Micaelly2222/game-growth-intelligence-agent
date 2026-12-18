import pytest

from game_growth.documents import (
    Document,
    clean_text,
    news_documents,
    similar_review_documents,
    split,
)
from game_growth.retrieval import SearchIndex
from tests.fakes import WordEmbedder


def document(app_id, text, doc_id=None):
    return Document(doc_id or f"store-{app_id}", app_id, "store", "Page", "https://x", text)


def test_clean_text_removes_markup_and_links():
    raw = "[p]Hi &amp; [b]welcome[/b][/p] <br> https://spam.example {STEAM_CLAN_IMAGE}/1/a.png end"
    assert clean_text(raw) == "Hi & welcome end"


def test_clean_text_keeps_score_in_brackets_free_text():
    assert clean_text("I give it [10/10] and 3 < 5") == "I give it [10/10] and 3 < 5"


def test_split_respects_limit_and_loses_no_word():
    text = " ".join(f"Sentence number {i} talks about jumping." for i in range(60))
    chunks = split(document(1, text), max_chars=300)
    assert all(len(c.text) <= 300 for c in chunks)
    joined = " ".join(c.text for c in chunks)
    assert all(f"number {i} talks" in joined for i in range(60))
    assert len({c.chunk_id for c in chunks}) == len(chunks)


def test_split_handles_text_without_punctuation():
    assert all(len(c.text) <= 100 for c in split(document(1, "word " * 200), max_chars=100))


def test_reviews_keep_only_negative_texts_without_the_author():
    payload = {
        "response": {
            "reviews": [
                {"recommendationid": "0", "review": "bad", "voted_up": False},
                {"recommendationid": "1", "review": "Great puzzles. " * 9, "voted_up": True},
                {
                    "recommendationid": "2",
                    "review": "The grappling hook feels amazing once you learn the timing of it.",
                    "voted_up": False,
                    "author": {"steamid": "76561190000000000"},
                },
            ]
        }
    }
    documents = similar_review_documents(1, 2, "Other", payload)
    assert [d.doc_id for d in documents] == ["similar-1-2"]
    assert documents[0].title == "Negative review of the similar game Other"
    assert "76561190000000000" not in repr(documents)


def test_empty_news():
    assert news_documents(1, {}) == []


@pytest.fixture
def index():
    texts = {
        1: "Grapple across rooftops and chain combos. Fishing is relaxing at night.",
        2: "Build a bakery and serve cats. Fishing for tuna is the main job.",
    }
    chunks = [c for app_id, t in texts.items() for c in split(document(app_id, t), max_chars=45)]
    return SearchIndex(chunks, WordEmbedder())


@pytest.mark.parametrize("mode", ["bm25", "embeddings", "hybrid"])
def test_search_finds_passage_in_every_mode(index, mode):
    assert "Grapple" in index.search("grapple rooftops", mode=mode)[0].chunk.text


def test_search_never_leaves_the_requested_game(index):
    hits = index.search("fishing", app_id=1, k=10)
    assert hits and {h.chunk.app_id for h in hits} == {1}


def test_search_edge_cases(index):
    assert index.search("fishing", app_id=999) == []
    assert index.search("   ") == []
    assert SearchIndex([], WordEmbedder()).search("x") == []
    with pytest.raises(ValueError):
        index.search("x", mode="magic")
