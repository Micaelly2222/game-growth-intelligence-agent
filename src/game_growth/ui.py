"""Peças visuais do painel. Todo texto de terceiros passa por escape antes de virar HTML."""

import csv
import io
from datetime import date
from html import escape
from urllib.parse import urlparse

from game_growth.parsing import parse_release_date

CSS = """
<style>
#MainMenu, footer {visibility: hidden}
.block-container {max-width: 1180px; padding-top: 3.2rem; padding-bottom: 4rem}
h1, h2, h3 {letter-spacing: -.02em}
.gg-brand {font-weight: 700; font-size: 1.02rem; margin-bottom: 1rem}
.gg-brand b {color: #F4B942}
.gg-hero {display: grid; grid-template-columns: 1.1fr 1fr; gap: 3rem; align-items: center;
  padding: 1.8rem 0 1.6rem}
.gg-top .gg-cover {box-shadow: 0 18px 50px rgba(0, 0, 0, .5)}
.gg-top p {margin: .9rem 0 0; font-size: 1rem; color: #EEF1EC}
.gg-top .gg-where {color: #F4B942; font-weight: 600; font-size: .88rem; display: block;
  margin-bottom: .6rem}
@media (max-width: 760px) {
  .gg-hero {display: block; padding: .6rem 0}
  .gg-hero .gg-top {display: none}
}
.gg-hero h1 {font-size: clamp(2rem, 4.6vw, 3.3rem); line-height: 1.06; margin: 0; padding: 0;
  max-width: 17ch}
.gg-hero p {color: #AEB9B4; font-size: 1.08rem; max-width: 62ch; margin: 1rem 0 0}
.gg-facts {display: flex; flex-wrap: wrap; gap: .4rem 2.2rem; margin: 1.3rem 0 .6rem}
.gg-facts div {color: #AEB9B4; font-size: .92rem}
.gg-facts strong {color: #EEF1EC; font-size: 1.5rem; margin-right: .35rem}
.gg-cover {position: relative; border-radius: 10px; overflow: hidden; background: #26313A;
  aspect-ratio: 460 / 215}
.gg-cover img {width: 100%; height: 100%; object-fit: cover; display: block}
.gg-score {position: absolute; right: .6rem; bottom: .6rem; background: #F4B942; color: #1A1406;
  font-weight: 800; font-size: 1.05rem; border-radius: 8px; padding: .18rem .55rem}
.gg-name {font-weight: 700; font-size: 1.12rem; line-height: 1.25; margin: .75rem 0 .3rem;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis}
.gg-line {color: #AEB9B4; font-size: .88rem; margin: 0 0 .55rem; white-space: nowrap;
  overflow: hidden; text-overflow: ellipsis}
.gg-chips {display: flex; flex-wrap: wrap; gap: .35rem; margin-bottom: .7rem}
.gg-chip {background: #26313A; color: #DDE4DF; border-radius: 6px; padding: .14rem .5rem;
  font-size: .8rem}
.gg-chip.soon {background: #F4B942; color: #1A1406; font-weight: 600}
.gg-chip.demo {background: #1E4A3E; color: #BFF0DC}
.gg-hook {font-size: .95rem; line-height: 1.45; color: #EEF1EC; margin: 0 0 .5rem;
  min-height: 4.35em; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical;
  overflow: hidden}
.gg-title {font-size: clamp(1.8rem, 4vw, 2.7rem); line-height: 1.1; font-weight: 800;
  letter-spacing: -.02em; margin: 0 0 .6rem}
.gg-stats {display: grid; grid-template-columns: repeat(2, 1fr); gap: 1rem 1.6rem;
  margin: 1.1rem 0}
.gg-stats span {display: block; color: #AEB9B4; font-size: .85rem}
.gg-stats strong {font-size: 1.35rem}
.gg-links a {color: #F4B942; margin-right: 1.2rem; font-weight: 600}
.gg-idea {background: #1B2329; border-radius: 12px; padding: 1.3rem 1.4rem; margin-bottom: 1rem}
.gg-idea h3 {font-size: 1.35rem; line-height: 1.3; margin: 0 0 .5rem; padding: 0}
.gg-idea ol {margin: .7rem 0 1rem; padding-left: 1.3rem}
.gg-idea li {margin-bottom: .35rem}
.gg-idea .gg-where {color: #F4B942; font-size: .88rem; font-weight: 600}
.gg-quote {color: #AEB9B4; font-size: .9rem; margin: 0}
.gg-quote a {color: #AEB9B4}
.gg-bar {margin-bottom: 1.05rem}
.gg-bar p {display: flex; justify-content: space-between; margin: 0 0 .35rem}
.gg-bar small {color: #AEB9B4}
.gg-track {height: 8px; border-radius: 4px; background: #26313A; overflow: hidden}
.gg-track div {height: 100%; background: #F4B942; border-radius: 4px}
</style>
"""


def safe_url(url: str | None) -> str | None:
    """Só aceita http e https: o site do estúdio é preenchido por terceiros."""
    if url and urlparse(url).scheme in ("http", "https") and urlparse(url).netloc:
        return escape(url, quote=True)
    return None


def days_left(raw: str, today: date) -> int | None:
    release = parse_release_date(raw)
    if release.precision != "day" or release.earliest is None:
        return None
    return (release.earliest - today).days


def sort_day(raw: str) -> date:
    return parse_release_date(raw).earliest or date.max


def days_text(days: int | None, t) -> str:
    if days is None:
        return t("No exact date")
    if days < 0:
        return t("Already released")
    if days == 0:
        return t("Releases today")
    return t("Tomorrow") if days == 1 else f"{t('In')} {days} {t('days')}"


def cover(report: dict, t, with_score: bool = True) -> str:
    image = safe_url(report.get("image"))
    picture = f'<img src="{image}" alt="{escape(report["name"])}" loading="lazy">' if image else ""
    if with_score:
        score = t.number(f"{report['facts']['score']:g}")
        picture += f'<div class="gg-score" title="{escape(t("Promotion score"))}">{score}</div>'
    return f'<div class="gg-cover">{picture}</div>'


def chips(report: dict, today: date, t) -> str:
    facts = report["facts"]
    days = days_left(facts["release"] or "", today)
    soon = " soon" if days is not None and 0 <= days <= 14 else ""
    found = [f'<span class="gg-chip{soon}">{escape(days_text(days, t))}</span>']
    if facts["has_demo"]:
        found.append(f'<span class="gg-chip demo">{escape(t("Has demo"))}</span>')
    found += [f'<span class="gg-chip">{escape(t(g))}</span>' for g in facts["genres"][:2]]
    return f'<div class="gg-chips">{"".join(found)}</div>'


def card(report: dict, today: date, t) -> str:
    facts, ideas = report["facts"], report["report"]["draft"]["video_ideas"]
    followers = t("Unknown") if facts["followers"] is None else t.number(f"{facts['followers']:,}")
    line = f"{t.date(facts['release'] or '')} · {followers} {t('followers')}"
    hook = t(ideas[0]["hook"]) if ideas else ""
    return (
        f'{cover(report, t)}<div class="gg-name">{escape(report["name"])}</div>'
        f'<div class="gg-line">{escape(line)}</div>{chips(report, today, t)}'
        f'<div class="gg-hook">{escape(hook)}</div>'
    )


def hero(title: str, intro: str, top: dict, t) -> str:
    """Abertura da página, com o jogo de maior nota ao lado do título."""
    ideas = top["report"]["draft"]["video_ideas"]
    hook = f"<p>{escape(t(ideas[0]['hook']))}</p>" if ideas else ""
    return (
        f'<div class="gg-hero"><div><h1>{escape(title)}</h1><p>{escape(intro)}</p></div>'
        f'<div class="gg-top"><span class="gg-where">{escape(t("Top pick"))}: '
        f"{escape(top['name'])}</span>{cover(top, t)}{hook}</div></div>"
    )


def quote(item: dict, sources: dict, t) -> str:
    source = sources[item["source_id"]]
    link = safe_url(source["url"])
    where = f' · <a href="{link}" target="_blank">{escape(t("open source"))}</a>' if link else ""
    title = escape(t(source["title"]))
    return f'<p class="gg-quote">“{escape(item["quote"])}”<br>{title}{where}</p>'


def idea(number: int, item: dict, sources: dict, t) -> str:
    shots = "".join(f"<li>{escape(t(shot))}</li>" for shot in item["shots"])
    return (
        f'<div class="gg-idea"><span class="gg-where">{escape(t("Idea"))} {number} · '
        f"{escape(item['platform'])}</span><h3>{escape(t(item['hook']))}</h3>"
        f"<ol>{shots}</ol>{quote(item, sources, t)}</div>"
    )


def bar(part: dict, t) -> str:
    share = 100 * part["points"] / part["maximum"]
    points = t.number(f"{part['points']:g}")
    return (
        f'<div class="gg-bar"><p><span>{escape(t(part["name"].title()))}</span>'
        f"<strong>{points} {escape(t('of'))} {part['maximum']:g}</strong></p>"
        f'<div class="gg-track"><div style="width:{share:.0f}%"></div></div>'
        f"<small>{escape(t(part['reason']))}</small></div>"
    )


def as_csv(reports: list[dict], t) -> bytes:
    """Lista para abrir no Excel. Texto que começa com sinal de fórmula ganha um apóstrofo."""
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";" if t.pt else ",")
    columns = ("Game", "Promotion score", "Release", "Followers", "Demo", "Studio", "Steam page")
    ideas = [f"{t('Idea')} {n}" for n in (1, 2, 3)]
    writer.writerow([*map(t, columns), *ideas])
    for report in reports:
        facts = report["facts"]
        hooks = [t(i["hook"]) for i in report["report"]["draft"]["video_ideas"]][:3]
        row = [
            report["name"],
            t.number(f"{facts['score']:g}"),
            t.date(facts["release"] or ""),
            facts["followers"] if facts["followers"] is not None else "",
            t("Yes" if facts["has_demo"] else "No"),
            ", ".join((report.get("studio") or {}).get("developers", [])),
            report["store_url"],
            *hooks,
        ]
        writer.writerow([f"'{v}" if str(v).startswith(("=", "+", "-", "@")) else v for v in row])
    return output.getvalue().encode("utf-8-sig")
