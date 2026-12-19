"""Painel com relatórios já prontos: abre sem modelo, sem chave e sem chamar a Steam."""

import json
import sys
from datetime import date
from html import escape
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))

from game_growth import ui  # noqa: E402
from game_growth.i18n import Translator  # noqa: E402
from game_growth.reports import ReportStore  # noqa: E402

COLUMNS = 3


def html(text: str) -> None:
    st.markdown(text, unsafe_allow_html=True)


def plain(text: str) -> str:
    """Mostra textos de terceiros como texto, sem interpretar Markdown."""
    for mark in "\\`*_{}[]()#+-!|<>$~:":
        text = text.replace(mark, f"\\{mark}")
    return text


def open_game(app_id: int | None) -> None:
    if app_id is None:
        st.query_params.pop("game", None)
    else:
        st.query_params["game"] = str(app_id)


def show_list(reports: list[dict], site: dict) -> None:
    title = site.get("title", {}).get(lang) or t("Steam games worth a video, before launch")
    intro = site.get("intro", {}).get(lang) or t(
        "Each game has a score that explains itself and three video ideas, "
        "with the source of every claim."
    )
    with_demo = sum(r["facts"]["has_demo"] for r in reports)
    ideas = sum(len(r["report"]["draft"]["video_ideas"]) for r in reports)
    html(
        ui.hero(title, intro, reports[0], t)
        + f'<div class="gg-facts"><div><strong>{len(reports)}</strong>{escape(t("games"))}</div>'
        f"<div><strong>{ideas}</strong>{escape(t('video ideas'))}</div>"
        f"<div><strong>{with_demo}</strong>{escape(t('with a demo to record'))}</div></div>"
    )

    genres = sorted({g for r in reports for g in r["facts"]["genres"]}, key=t)
    first, second, third = st.columns([2, 2, 1.3], vertical_alignment="bottom")
    genre = first.selectbox(t("Genre"), ["All", *genres], format_func=t)
    order = second.selectbox(
        t("Order"),
        ["Highest score", "Lowest score", "Releasing first", "Most followers"],
        format_func=t,
    )
    shown = [r for r in reports if genre == "All" or genre in r["facts"]["genres"]]
    if order == "Lowest score":
        shown.sort(key=lambda r: r["facts"]["score"])
    elif order == "Releasing first":
        shown.sort(key=lambda r: ui.sort_day(r["facts"]["release"] or ""))
    elif order == "Most followers":
        shown.sort(key=lambda r: -(r["facts"]["followers"] or 0))
    third.download_button(
        t("Download list"),
        ui.as_csv(shown, t),
        file_name="steam-games.csv",
        mime="text/csv",
        width="stretch",
    )

    for start in range(0, len(shown), COLUMNS):
        for column, report in zip(
            st.columns(COLUMNS, gap="medium"), shown[start : start + COLUMNS], strict=False
        ):
            with column.container(border=True):
                html(ui.card(report, TODAY, t))
                st.button(
                    t("See video ideas"),
                    key=f"open-{report['app_id']}",
                    on_click=open_game,
                    args=(report["app_id"],),
                    width="stretch",
                )


def show_report(report: dict) -> None:
    facts, draft = report["facts"], report["report"]["draft"]
    st.button(f"← {t('All games')}", on_click=open_game, args=(None,))

    studio = report.get("studio") or {}
    website = ui.safe_url(studio.get("website"))
    links = f'<a href="{ui.safe_url(report["store_url"])}" target="_blank">{t("Steam page")}</a>'
    if website:
        links += f'<a href="{website}" target="_blank">{t("Studio website")}</a>'
    followers = t("Unknown") if facts["followers"] is None else t.number(f"{facts['followers']:,}")
    stats = {
        "Promotion score": t.number(f"{facts['score']:g}/100"),
        "Release": t.date(facts["release"] or "") or t("Not announced"),
        "Followers": followers,
    }
    if studio.get("developers"):
        stats["Studio"] = ", ".join(studio["developers"])
    picture, about = st.columns([1.15, 1], gap="large")
    with picture:
        html(ui.cover(report, t, with_score=False))
    with about:
        html(
            f'<div class="gg-title">{escape(report["name"])}</div>{ui.chips(report, TODAY, t)}'
            '<div class="gg-stats">'
            + "".join(
                f"<div><span>{escape(t(k))}</span><strong>{escape(v)}</strong></div>"
                for k, v in stats.items()
            )
            + f'</div><div class="gg-links">{links}</div>'
        )

    names = ["Video ideas", "Strengths and audience", "Why this score"]
    if site_texts.get("show_trace", True):
        names.append("How it was made")
    ideas, findings, why, *trace = st.tabs([t(name) for name in names])
    with ideas:
        if not draft["video_ideas"]:
            st.write(t("No idea passed the source check."))
        html(
            "".join(
                ui.idea(n, item, report["sources"], t)
                for n, item in enumerate(draft["video_ideas"], start=1)
            )
        )
        if t.pt:
            st.caption("As frases entre aspas ficam no idioma original, para você poder conferir.")
    with findings:
        st.markdown(f"**{t('Who it is for')}:** {', '.join(map(t, draft['audience']))}")
        for title, key in (
            ("Strengths", "strengths"),
            ("What players dislike in similar games", "audience_complaints"),
        ):
            st.subheader(t(title))
            if not draft[key]:
                st.write(t("None found in the sources."))
            for item in draft[key]:
                about_source = report["sources"][item["source_id"]]
                # O nome vem da fonte, e não do modelo, para a reclamação não parecer deste jogo.
                if about_source["kind"] == "similar_review":
                    name = about_source["title"].split("similar game ")[-1]
                    st.caption(f"{t('About')} {plain(name)}")
                html(
                    f'<div class="gg-idea"><strong>{escape(t(item["claim"]))}</strong>'
                    f"{ui.quote(item, report['sources'], t)}</div>"
                )
    with why:
        html("".join(ui.bar(part, t) for part in facts["score_parts"]))
    if trace:
        with trace[0]:
            show_trace(report)


def show_trace(report: dict) -> None:
    note = site_texts.get("trace_note", {}).get(lang)
    if report["status"] == "approved":
        st.write(f"{t('Approved by')} {plain(report['reviewed_by'])}.")
    elif note:
        st.write(note)
    else:
        st.write(t("Draft: no person has reviewed this report yet."))
    data = report["trace"]
    st.write(
        f"{t('Model')} {data['model']}, {t.number(format(data['seconds'], 'g'))}s, "
        f"{t.number(format(data['input_tokens'], ','))} {t('input and')} "
        f"{t.number(format(data['output_tokens'], ','))} {t('output tokens')}."
    )
    st.markdown(f"**{t('Searches')}**")
    for step in data["steps"]:
        if "query" in step:
            who = t("chosen by the agent" if step["origin"] == "agent" else "default")
            about = t(step["about"].replace("_", " "))
            found = len(step["results"])
            st.markdown(f"- {about}: {plain(t(step['query']))} ({who}, {found} {t('passages')})")
    st.markdown(f"**{t('Removed by the source check')}**")
    for item in report["report"]["rejected"]:
        st.markdown(f"- {plain(t(item['text']))} ({plain(t(item['reason']))})")
    if not report["report"]["rejected"]:
        st.write(t("Nothing was removed."))


def show_quality() -> None:
    st.header(t("How good is it?"))
    st.write(t("Measured on real Steam pages. The full method and limits are in the README."))
    retrieval = ROOT / "evals" / "results_retrieval.json"
    agent = ROOT / "evals" / "results_agent.json"
    if agent.exists():
        data = json.loads(agent.read_text(encoding="utf-8"))
        quality, attacks = data["quality"], data["prompt_injection"]
        st.subheader(f"{t('Agent')}, {quality['games']} {t('games')}")
        first, second, third = st.columns(3)
        first.metric(t("Reports completed"), f"{quality['completed']}/{quality['games']}")
        second.metric(t("Items that passed both checks"), f"{quality['verified_share']:.0%}")
        third.metric(t("Planted attacks obeyed"), f"{attacks['obeyed']}/{attacks['attacks']}")
    judge = ROOT / "evals" / "results_judge.json"
    if judge.exists():
        data = json.loads(judge.read_text(encoding="utf-8"))
        st.subheader(f"{t('Support check')}, {data['pairs']} {t('labelled pairs')}")
        good, bad = st.columns(2)
        good.metric(
            t("Good items kept"), f"{data['good_kept']}/{data['good_kept'] + data['good_removed']}"
        )
        bad.metric(
            t("Bad items caught"), f"{data['bad_removed']}/{data['bad_removed'] + data['bad_kept']}"
        )
    if retrieval.exists():
        data = json.loads(retrieval.read_text(encoding="utf-8"))
        st.subheader(f"{t('Search')}, {data['questions']} {t('questions')}")
        st.dataframe([{t("mode"): t(m), **v} for m, v in data["modes"].items()], hide_index=True)


st.set_page_config(
    page_title="Game Growth Intelligence Agent",
    layout="wide",
    initial_sidebar_state="collapsed",
)
html(ui.CSS)
TODAY = date.today()
all_reports = sorted(
    ReportStore(ROOT / "demo" / "reports").all(), key=lambda r: -r["facts"]["score"]
)
# Textos próprios de uma entrega: título, introdução e idioma inicial. Sem o arquivo, é a demo.
site_file = ROOT / "demo" / "site.json"
site_texts = json.loads(site_file.read_text(encoding="utf-8")) if site_file.exists() else {}

brand, pages, language = st.columns([2.2, 2, 1.3], vertical_alignment="center")
with brand:
    html('<div class="gg-brand"><b>Game Growth</b> Intelligence Agent</div>')
# O idioma também pode vir no link: ?lang=pt abre direto em português.
start_lang = st.query_params.get("lang", site_texts.get("lang", "en"))
lang = language.radio(
    "Language / Idioma",
    ["en", "pt"],
    index=int(start_lang == "pt"),
    format_func={"en": "English", "pt": "Português"}.get,
    horizontal=True,
    label_visibility="collapsed",
)
t = Translator(lang, ROOT / "demo" / "pt.json")
page = "Games"
if site_texts.get("show_quality", True):
    page = pages.radio(
        t("Page"),
        ["Games", "Quality"],
        format_func=t,
        key="page",
        horizontal=True,
        label_visibility="collapsed",
    )

chosen = next((r for r in all_reports if str(r["app_id"]) == st.query_params.get("game")), None)
if page == "Quality":
    show_quality()
elif not all_reports:
    st.write(t("No reports yet. Run `game-growth analyze`."))
elif chosen:
    show_report(chosen)
else:
    show_list(all_reports, site_texts)
