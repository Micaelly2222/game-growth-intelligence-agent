from datetime import date
from pathlib import Path

import pytest

from game_growth import ui
from game_growth.i18n import Translator

TODAY = date(2026, 12, 19)
EN = Translator("en", Path("unused"))


def report(**changes):
    return {
        "app_id": 1,
        "name": "<script>alert(1)</script>",
        "store_url": "https://store.steampowered.com/app/1/",
        "image": "https://example.com/a.jpg",
        "facts": {
            "release": "Jan 8, 2027",
            "score": 90.0,
            "has_demo": True,
            "genres": ["Action"],
            "followers": 1200,
        },
        "report": {"draft": {"video_ideas": [{"hook": "<b>bold</b>"}]}},
    } | changes


def test_card_escapes_text_written_by_others():
    result = ui.card(report(), TODAY, EN)
    assert "<script>" not in result and "<b>bold" not in result
    assert "In 20 days" in result and "1,200 followers" in result


@pytest.mark.parametrize(
    "url", ["javascript:alert(1)", "data:text/html,x", "//example.com", "", None]
)
def test_strange_links_are_dropped(url):
    assert ui.safe_url(url) is None


def test_link_cannot_close_the_attribute():
    assert '"' not in ui.safe_url('https://example.com/" onclick="x')


def test_days_are_counted_from_today():
    assert ui.days_text(ui.days_left("Dec 18, 2026", TODAY), EN) == "Already released"
    assert ui.days_text(ui.days_left("Dec 19, 2026", TODAY), EN) == "Releases today"
    assert ui.days_text(ui.days_left("2027", TODAY), EN) == "No exact date"


def test_csv_does_not_run_formulas():
    text = ui.as_csv([report(name="=1+1")], EN).decode("utf-8-sig")
    assert "'=1+1" in text
