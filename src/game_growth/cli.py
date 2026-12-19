import argparse
import logging
import sys
from datetime import UTC, date, datetime

from game_growth.collect import collect, collect_documents
from game_growth.documents import split
from game_growth.llm import LLMError, build_llm
from game_growth.models import Game, Score
from game_growth.profile import Profile
from game_growth.reports import ReportStore
from game_growth.scoring import score_game
from game_growth.steam import SteamClient, SteamError
from game_growth.storage import Storage


def ranking(
    games: list[Game], today: date, profile: Profile | None = None
) -> list[tuple[Game, Score]]:
    scored = [(g, score_game(g, today, profile)) for g in games]
    valid = [item for item in scored if item[1].excluded_reason is None]
    return sorted(valid, key=lambda item: (-item[1].total, item[0].app_id))


def build_index(storage: Storage):
    from game_growth.retrieval import FastEmbedder, SearchIndex

    chunks = [chunk for document in storage.documents() for chunk in split(document)]
    return SearchIndex(chunks, FastEmbedder())


def _positive(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be greater than zero")
    return value


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="game-growth")
    parser.add_argument("--db", default="data/games.db")
    parser.add_argument("--reports", default="demo/reports")
    parser.add_argument("--profile", type=Profile.load, help="JSON file with client preferences")
    commands = parser.add_subparsers(dest="command", required=True)

    command = commands.add_parser("collect", help="collect upcoming Steam games")
    command.add_argument("--limit", type=_positive, default=50)
    command = commands.add_parser("rank", help="show the games with the highest score")
    command.add_argument("--top", type=_positive, default=10)
    command = commands.add_parser("sources", help="collect store, news and review texts")
    command.add_argument("--top", type=_positive, default=20)
    command = commands.add_parser("analyze", help="run the agent and save draft reports")
    command.add_argument("--top", type=_positive, default=5)
    command.add_argument("--provider", choices=("ollama", "claude"), default="ollama")
    command.add_argument("--model")
    command = commands.add_parser("approve", help="mark a draft as reviewed by a person")
    command.add_argument("app_id", type=_positive)
    command.add_argument("--reviewer", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    # No Windows a saída redirecionada não é UTF-8 e quebra com nomes de jogos em japonês.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    storage = Storage(args.db)
    try:
        return COMMANDS[args.command](args, storage)
    except SteamError as exc:
        print(f"Steam is unavailable: {exc}", file=sys.stderr)
        return 1
    finally:
        storage.close()


def _collect(args, storage: Storage) -> int:
    summary = collect(SteamClient(), storage, args.limit, datetime.now(UTC))
    print(
        f"{summary.found} found, {summary.saved} saved, {summary.reused} up to date, "
        f"{summary.skipped} skipped, {summary.failed} failed"
    )
    return 1 if summary.failed else 0


def _rank(args, storage: Storage) -> int:
    top = ranking(storage.games(), date.today(), args.profile)[: args.top]
    for position, (game, score) in enumerate(top, start=1):
        print(f"\n{position}. {game.name}: {score.total:g}/100  {game.store_url}")
        for part in score.components:
            print(f"   {part.points:>4g}/{part.maximum:<3g} {part.reason}")
    return 0


def _sources(args, storage: Storage) -> int:
    games = [g for g, _ in ranking(storage.games(), date.today(), args.profile)[: args.top]]
    saved, failed = collect_documents(SteamClient(), storage, games)
    print(f"{saved} texts from {len(games) - failed} games, {failed} failed")
    return 1 if failed else 0


def _analyze(args, storage: Storage) -> int:
    from game_growth.agent import GrowthAgent

    with_sources = {d.app_id for d in storage.documents()}
    games = [
        g
        for g, _ in ranking(storage.games(), date.today(), args.profile)
        if g.app_id in with_sources
    ]
    if not games:
        print("No sources yet. Run `game-growth sources` first.", file=sys.stderr)
        return 1
    agent = GrowthAgent(
        build_llm(args.provider, args.model),
        build_index(storage),
        date.today(),
        profile=args.profile,
    )
    store = ReportStore(args.reports)
    failed = 0
    for game in games[: args.top]:
        try:
            result = agent.run(game)
        except LLMError as exc:
            print(f"{game.name}: {exc}", file=sys.stderr)
            failed += 1
            continue
        store.save(result.to_dict(), datetime.now(UTC))
        print(
            f"{game.name}: {result.report.kept} items kept, "
            f"{len(result.report.rejected)} rejected, {result.trace.seconds}s"
        )
    return 1 if failed else 0


def _approve(args, storage: Storage) -> int:
    try:
        report = ReportStore(args.reports).approve(args.app_id, args.reviewer)
    except FileNotFoundError:
        print(f"No report for {args.app_id}", file=sys.stderr)
        return 1
    print(f"{report['name']} approved by {report['reviewed_by']}")
    return 0


COMMANDS = {
    "collect": _collect,
    "rank": _rank,
    "sources": _sources,
    "analyze": _analyze,
    "approve": _approve,
}

if __name__ == "__main__":
    raise SystemExit(main())
