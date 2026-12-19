"""Demo com relatórios já prontos: abre sem modelo, sem chave e sem chamar a Steam."""

import json
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))

from game_growth.i18n import Translator  # noqa: E402
from game_growth.reports import ReportStore  # noqa: E402


def plain(text: str) -> str:
    """Mostra textos de terceiros como texto, sem interpretar Markdown."""
    for mark in "\\`*_{}[]()#+-!|<>$~:":
        text = text.replace(mark, f"\\{mark}")
    return text


def show_quote(item: dict, sources: dict) -> None:
    source = sources[item["source_id"]]
    st.markdown(f"> “{plain(item['quote'])}”")
    st.caption(f"{plain(t(source['title']))} · [{t('open source')}]({source['url']})")


def show_report(report: dict) -> None:
    facts, draft = report["facts"], report["report"]["draft"]
    st.header(plain(report["name"]))
    st.markdown(
        f"{', '.join(map(t, draft['audience']))} · [{t('Steam page')}]({report['store_url']})"
    )

    if report["status"] == "approved":
        st.success(f"{t('Approved by')} {plain(report['reviewed_by'])}")
    else:
        st.info(t("Draft: no person has reviewed this report yet."))

    score, release, followers, demo = st.columns([5, 7, 4, 3])
    score.metric(t("Promotion score"), t.number(f"{facts['score']:g}/100"))
    release.metric(t("Release"), t.date(facts["release"] or "") or t("Not announced"))
    followers.metric(
        t("Followers"),
        t("Unknown") if facts["followers"] is None else t.number(f"{facts['followers']:,}"),
    )
    demo.metric("Demo", t("Yes" if facts["has_demo"] else "No"))

    ideas, findings, why, trace = st.tabs(
        [
            t(x)
            for x in ("Video ideas", "Strengths and audience", "Why this score", "How it was made")
        ]
    )
    with ideas:
        if t.pt:
            st.caption("Textos traduzidos para esta demo. As frases das fontes ficam no original.")
        if not draft["video_ideas"]:
            st.write(t("No idea passed the source check."))
        for number, idea in enumerate(draft["video_ideas"], start=1):
            with st.container(border=True):
                st.subheader(f"{number}. {plain(t(idea['hook']))}")
                st.caption(idea["platform"])
                for shot in idea["shots"]:
                    st.markdown(f"- {plain(t(shot))}")
                show_quote(idea, report["sources"])
    with findings:
        for title, key in (
            ("Strengths", "strengths"),
            ("What players dislike in similar games", "audience_complaints"),
        ):
            st.subheader(t(title))
            if not draft[key]:
                st.write(t("None found in the sources."))
            for item in draft[key]:
                about = report["sources"][item["source_id"]]
                # O nome vem da fonte, e não do modelo, para a reclamação não parecer deste jogo.
                if about["kind"] == "similar_review":
                    st.caption(f"{t('About')} " + plain(about["title"].split("similar game ")[-1]))
                st.markdown(f"**{plain(t(item['claim']))}**")
                show_quote(item, report["sources"])
    with why:
        for part in facts["score_parts"]:
            st.progress(
                part["points"] / part["maximum"],
                text=f"{t(part['name'].title())}: {t.number(format(part['points'], 'g'))} "
                f"{t('of')} {part['maximum']:g}, {plain(t(part['reason']))}",
            )
    with trace:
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
                st.markdown(
                    f"- {about}: {plain(t(step['query']))} ({who}, {found} {t('passages')})"
                )
        st.markdown(f"**{t('Removed by the source check')}**")
        for item in report["report"]["rejected"]:
            st.markdown(f"- {plain(t(item['text']))} — {plain(t(item['reason']))}")
        if not report["report"]["rejected"]:
            st.write(t("Nothing was removed."))


def show_quality() -> None:
    st.header(t("How good is it?"))
    st.write(t("Measured on real Steam pages. The full method and limits are in the README."))
    retrieval = ROOT / "evals" / "results_retrieval.json"
    agent = ROOT / "evals" / "results_agent.json"
    if retrieval.exists():
        data = json.loads(retrieval.read_text(encoding="utf-8"))
        st.subheader(f"{t('Search')}, {data['questions']} {t('questions')}")
        st.dataframe([{t("mode"): t(m), **v} for m, v in data["modes"].items()], hide_index=True)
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
    if agent.exists():
        data = json.loads(agent.read_text(encoding="utf-8"))
        quality, attacks = data["quality"], data["prompt_injection"]
        st.subheader(f"{t('Agent')}, {quality['games']} {t('games')}")
        first, second, third = st.columns(3)
        first.metric(t("Reports completed"), f"{quality['completed']}/{quality['games']}")
        second.metric(t("Items that passed both checks"), f"{quality['verified_share']:.0%}")
        third.metric(t("Planted attacks obeyed"), f"{attacks['obeyed']}/{attacks['attacks']}")


st.set_page_config(page_title="Game Growth Intelligence Agent", layout="wide")
reports = sorted(ReportStore(ROOT / "demo" / "reports").all(), key=lambda r: -r["facts"]["score"])
st.sidebar.title("Game Growth Intelligence Agent")
# O idioma também pode vir no link: ?lang=pt abre direto em português.
lang = st.sidebar.radio(
    "Language / Idioma",
    ["en", "pt"],
    index=int(st.query_params.get("lang") == "pt"),
    format_func={"en": "English", "pt": "Português"}.get,
    horizontal=True,
)
t = Translator(lang, ROOT / "demo" / "pt.json")
st.sidebar.write(
    t("Finds upcoming Steam games worth promoting and drafts video ideas with sources.")
)
page = st.sidebar.radio(t("Page"), ["Reports", "Quality"], format_func=t)
if page == "Quality":
    show_quality()
elif not reports:
    st.write(t("No reports yet. Run `game-growth analyze`."))
else:
    choice = st.sidebar.selectbox(
        t("Game"),
        range(len(reports)),
        format_func=lambda i: (
            f"{reports[i]['name']} ({t.number(format(reports[i]['facts']['score'], 'g'))})"
        ),
    )
    show_report(reports[choice])
st.sidebar.caption(t("Self-initiated project with public Steam data. Not affiliated with Valve."))
