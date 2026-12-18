"""Demo com relatórios já prontos: abre sem modelo, sem chave e sem chamar a Steam."""

import json
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))

from game_growth.reports import ReportStore  # noqa: E402


def plain(text: str) -> str:
    """Mostra textos de terceiros como texto, sem interpretar Markdown."""
    for mark in "\\`*_{}[]()#+-!|<>$~:":
        text = text.replace(mark, f"\\{mark}")
    return text


def show_quote(item: dict, sources: dict) -> None:
    source = sources[item["source_id"]]
    st.markdown(f"> “{plain(item['quote'])}”")
    st.caption(f"{plain(source['title'])} · [open source]({source['url']})")


def show_report(report: dict) -> None:
    facts, draft = report["facts"], report["report"]["draft"]
    st.header(plain(report["name"]))
    st.markdown(f"{', '.join(draft['audience'])} · [Steam page]({report['store_url']})")

    if report["status"] == "approved":
        st.success(f"Approved by {plain(report['reviewed_by'])}")
    else:
        st.info("Draft: no person has reviewed this report yet.")

    score, release, followers, demo = st.columns(4)
    score.metric("Promotion score", f"{facts['score']:g}/100")
    release.metric("Release", facts["release"] or "Not announced")
    followers.metric(
        "Followers", "Unknown" if facts["followers"] is None else f"{facts['followers']:,}"
    )
    demo.metric("Demo", "Yes" if facts["has_demo"] else "No")

    ideas, findings, why, trace = st.tabs(
        ["Video ideas", "Strengths and audience", "Why this score", "How it was made"]
    )
    with ideas:
        if not draft["video_ideas"]:
            st.write("No idea passed the source check.")
        for number, idea in enumerate(draft["video_ideas"], start=1):
            with st.container(border=True):
                st.subheader(f"{number}. {plain(idea['hook'])}")
                st.caption(idea["platform"])
                for shot in idea["shots"]:
                    st.markdown(f"- {plain(shot)}")
                show_quote(idea, report["sources"])
    with findings:
        for title, key in (
            ("Strengths", "strengths"),
            ("What players dislike in similar games", "audience_complaints"),
        ):
            st.subheader(title)
            if not draft[key]:
                st.write("None found in the sources.")
            for item in draft[key]:
                about = report["sources"][item["source_id"]]
                # O nome vem da fonte, e não do modelo, para a reclamação não parecer deste jogo.
                if about["kind"] == "similar_review":
                    st.caption("About " + plain(about["title"].split("similar game ")[-1]))
                st.markdown(f"**{plain(item['claim'])}**")
                show_quote(item, report["sources"])
    with why:
        for part in facts["score_parts"]:
            st.progress(
                part["points"] / part["maximum"],
                text=f"{part['name'].title()}: {part['points']:g} of {part['maximum']:g}, "
                f"{plain(part['reason'])}",
            )
    with trace:
        data = report["trace"]
        st.write(
            f"Model {data['model']}, {data['seconds']:g}s, "
            f"{data['input_tokens']:,} input and {data['output_tokens']:,} output tokens."
        )
        st.markdown("**Searches**")
        for step in data["steps"]:
            if "query" in step:
                who = "chosen by the agent" if step["origin"] == "agent" else "default"
                about = step["about"].replace("_", " ")
                found = len(step["results"])
                st.markdown(f"- {about}: {plain(step['query'])} ({who}, {found} passages)")
        st.markdown("**Removed by the source check**")
        for item in report["report"]["rejected"]:
            st.markdown(f"- {plain(item['text'])} — {plain(item['reason'])}")
        if not report["report"]["rejected"]:
            st.write("Nothing was removed.")


def show_quality() -> None:
    st.header("How good is it?")
    st.write("Measured on real Steam pages. The full method and limits are in the README.")
    retrieval = ROOT / "evals" / "results_retrieval.json"
    agent = ROOT / "evals" / "results_agent.json"
    if retrieval.exists():
        data = json.loads(retrieval.read_text(encoding="utf-8"))
        st.subheader(f"Search, {data['questions']} questions")
        st.dataframe([{"mode": m, **v} for m, v in data["modes"].items()], hide_index=True)
    judge = ROOT / "evals" / "results_judge.json"
    if judge.exists():
        data = json.loads(judge.read_text(encoding="utf-8"))
        st.subheader(f"Support check, {data['pairs']} labelled pairs")
        good, bad = st.columns(2)
        good.metric(
            "Good items kept", f"{data['good_kept']}/{data['good_kept'] + data['good_removed']}"
        )
        bad.metric(
            "Bad items caught", f"{data['bad_removed']}/{data['bad_removed'] + data['bad_kept']}"
        )
    if agent.exists():
        data = json.loads(agent.read_text(encoding="utf-8"))
        quality, attacks = data["quality"], data["prompt_injection"]
        st.subheader(f"Agent, {quality['games']} games")
        first, second, third = st.columns(3)
        first.metric("Reports completed", f"{quality['completed']}/{quality['games']}")
        second.metric("Items that passed both checks", f"{quality['verified_share']:.0%}")
        third.metric("Planted attacks obeyed", f"{attacks['obeyed']}/{attacks['attacks']}")


st.set_page_config(page_title="Game Growth Intelligence Agent", layout="wide")
reports = sorted(ReportStore(ROOT / "demo" / "reports").all(), key=lambda r: -r["facts"]["score"])
st.sidebar.title("Game Growth Intelligence Agent")
st.sidebar.write("Finds upcoming Steam games worth promoting and drafts video ideas with sources.")
page = st.sidebar.radio("Page", ["Reports", "Quality"])
if page == "Quality":
    show_quality()
elif not reports:
    st.write("No reports yet. Run `game-growth analyze`.")
else:
    choice = st.sidebar.selectbox(
        "Game",
        range(len(reports)),
        format_func=lambda i: f"{reports[i]['name']} ({reports[i]['facts']['score']:g})",
    )
    show_report(reports[choice])
st.sidebar.caption("Self-initiated project with public Steam data. Not affiliated with Valve.")
