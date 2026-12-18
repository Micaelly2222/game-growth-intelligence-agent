import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date, datetime

from bs4 import BeautifulSoup

from game_growth.models import Game, ReleaseDate

DAY_FORMATS = ("%b %d, %Y", "%d %b, %Y", "%B %d, %Y", "%d %B, %Y")
MONTH_FORMATS = ("%B %Y", "%b %Y")


def parse_release_date(raw: str) -> ReleaseDate:
    text = (raw or "").strip()

    for fmt in DAY_FORMATS:
        try:
            return ReleaseDate(text, "day", datetime.strptime(text, fmt).date())
        except ValueError:
            pass
    for fmt in MONTH_FORMATS:
        try:
            return ReleaseDate(text, "month", datetime.strptime(text, fmt).date())
        except ValueError:
            pass
    if match := re.fullmatch(r"Q([1-4]) (\d{4})", text):
        quarter, year = int(match[1]), int(match[2])
        return ReleaseDate(text, "quarter", date(year, 3 * quarter - 2, 1))
    if re.fullmatch(r"20\d{2}", text):
        return ReleaseDate(text, "year", date(int(text), 1, 1))
    return ReleaseDate(text, "unknown")


@dataclass(frozen=True)
class SearchRow:
    app_id: int
    name: str
    tag_ids: tuple[int, ...]
    reviews: int


def parse_rows(payload: dict) -> list[SearchRow]:
    soup = BeautifulSoup(payload.get("results_html", ""), "html.parser")
    rows = []
    for row in soup.select("a.search_result_row[data-ds-appid]"):
        if not row["data-ds-appid"].isdigit():
            continue
        title = row.select_one(".title")
        summary = row.select_one(".search_review_summary")
        tooltip = summary.get("data-tooltip-html", "") if summary else ""
        count = re.search(r"of the ([\d,]+) user reviews", tooltip)
        rows.append(
            SearchRow(
                int(row["data-ds-appid"]),
                title.get_text(strip=True) if title else "",
                tuple(json.loads(row.get("data-ds-tagids") or "[]")),
                int(count[1].replace(",", "")) if count else 0,
            )
        )
    return rows


def parse_search(payload: dict) -> list[int]:
    """IDs dos jogos na ordem da busca. Pacotes trazem vários IDs juntos e ficam de fora."""
    return list(dict.fromkeys(row.app_id for row in parse_rows(payload)))


def parse_game(app_id: int, payload: dict | None) -> Game | None:
    """None quando a Steam não devolve o jogo (removido, bloqueado na região) ou não é jogo."""
    entry = (payload or {}).get(str(app_id)) or {}
    data = entry.get("data")
    if not entry.get("success") or not data or data.get("type") != "game":
        return None

    release = data.get("release_date") or {}
    return Game(
        app_id=app_id,
        name=data["name"],
        short_description=data.get("short_description", ""),
        coming_soon=bool(release.get("coming_soon")),
        release=parse_release_date(release.get("date", "")),
        has_demo=bool(data.get("demos")),
        trailers=len(data.get("movies") or []),
        screenshots=len(data.get("screenshots") or []),
        genres=tuple(g["description"] for g in data.get("genres") or []),
        developers=tuple(data.get("developers") or []),
        publishers=tuple(data.get("publishers") or []),
        descriptor_ids=tuple((data.get("content_descriptors") or {}).get("ids") or []),
        website=data.get("website"),
    )


def parse_followers(xml_text: str) -> int | None:
    """Só o total de membros do hub. Os perfis que vêm na mesma resposta são ignorados."""
    try:
        node = ET.fromstring(xml_text).find("memberCount")
    except ET.ParseError:
        return None
    if node is None or not (node.text or "").strip().isdigit():
        return None
    return int(node.text)


def to_json(values: tuple) -> str:
    return json.dumps(list(values), ensure_ascii=False)
