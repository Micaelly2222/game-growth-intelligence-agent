import json
from pathlib import Path

import pytest

from game_growth.i18n import Translator

ROOT = Path(__file__).parent.parent


def open_app(**params):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30)
    for name, value in params.items():
        app.query_params[name] = value
    return app.run()


def page_text(app) -> str:
    return " ".join(m.value for m in app.markdown)


@pytest.mark.parametrize("lang", ["en", "pt"])
def test_list_and_quality_open_without_error(lang):
    app = open_app(lang=lang)
    assert not app.exception
    app.radio(key="page").set_value("Quality").run()
    assert not app.exception


@pytest.mark.parametrize("path", sorted((ROOT / "demo" / "reports").glob("*.json")))
def test_every_game_page_opens(path):
    app = open_app(game=path.stem, lang="pt")
    assert not app.exception
    assert "gg-title" in page_text(app)


def test_card_button_opens_the_game():
    app = open_app()
    button = next(b for b in app.button if b.key.startswith("open-"))
    button.click().run()
    assert not app.exception
    assert "gg-title" in page_text(app)


def test_lowest_score_comes_first_when_chosen():
    app = open_app(lang="en")
    app.selectbox[1].set_value("Lowest score").run()
    assert not app.exception
    scores = {
        f"open-{p.stem}": json.loads(p.read_text(encoding="utf-8"))["facts"]["score"]
        for p in (ROOT / "demo" / "reports").glob("*.json")
    }
    shown = [scores[b.key] for b in app.button if b.key in scores]
    assert len(shown) == len(scores)
    assert shown == sorted(shown)


def test_unknown_game_in_the_link_falls_back_to_the_list():
    app = open_app(game="999")
    assert not app.exception
    assert "gg-hero" in page_text(app)


def test_every_text_of_the_demo_has_a_translation():
    t = Translator("pt", ROOT / "demo" / "pt.json")
    missing = []
    for path in (ROOT / "demo" / "reports").glob("*.json"):
        report = json.loads(path.read_text(encoding="utf-8"))
        draft = report["report"]["draft"]
        texts = [*draft["audience"], *(p["reason"] for p in report["facts"]["score_parts"])]
        texts += [i["claim"] for i in draft["strengths"] + draft["audience_complaints"]]
        for idea in draft["video_ideas"]:
            texts += [idea["hook"], *idea["shots"]]
        for item in report["report"]["rejected"]:
            texts += [item["text"], item["reason"]]
        texts += [s["query"] for s in report["trace"]["steps"] if "query" in s]
        missing += [text for text in texts if t(text) == text]
    assert missing == []


def test_english_is_never_changed():
    t = Translator("en", ROOT / "demo" / "pt.json")
    assert t("Strengths") == "Strengths"
    assert t.number("3,626") == "3,626"
