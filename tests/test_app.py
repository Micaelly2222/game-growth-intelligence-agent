import json
from pathlib import Path

import pytest

from game_growth.i18n import Translator

ROOT = Path(__file__).parent.parent


@pytest.mark.parametrize("lang", ["en", "pt"])
@pytest.mark.parametrize("page", ["Reports", "Quality"])
def test_pages_open_without_error(page, lang):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    app.sidebar.radio[0].set_value(lang).run()
    app.sidebar.radio[1].set_value(page).run()
    assert not app.exception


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
