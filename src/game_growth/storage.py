import json
import sqlite3
from dataclasses import replace
from datetime import date, datetime, timedelta
from pathlib import Path

from game_growth.documents import Document
from game_growth.models import Game
from game_growth.parsing import parse_release_date, to_json

SCHEMA = """
CREATE TABLE IF NOT EXISTS games (
    app_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    short_description TEXT NOT NULL,
    coming_soon INTEGER NOT NULL,
    release_raw TEXT NOT NULL,
    has_demo INTEGER NOT NULL,
    trailers INTEGER NOT NULL,
    screenshots INTEGER NOT NULL,
    genres TEXT NOT NULL,
    developers TEXT NOT NULL,
    publishers TEXT NOT NULL,
    descriptor_ids TEXT NOT NULL,
    website TEXT,
    followers INTEGER,
    tags TEXT NOT NULL DEFAULT '[]',
    image TEXT,
    collected_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS daily_snapshots (
    app_id INTEGER NOT NULL REFERENCES games(app_id),
    day TEXT NOT NULL,
    followers INTEGER,
    has_demo INTEGER NOT NULL,
    release_raw TEXT NOT NULL,
    PRIMARY KEY (app_id, day)
);
CREATE TABLE IF NOT EXISTS documents (
    doc_id TEXT PRIMARY KEY,
    app_id INTEGER NOT NULL REFERENCES games(app_id),
    kind TEXT NOT NULL,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    found INTEGER NOT NULL,
    saved INTEGER NOT NULL,
    reused INTEGER NOT NULL,
    skipped INTEGER NOT NULL,
    failed INTEGER NOT NULL
);
"""


class Storage:
    def __init__(self, path: str | Path):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA foreign_keys = ON")
        self._db.executescript(SCHEMA)
        self._add_new_columns()

    def _add_new_columns(self) -> None:
        """Bancos criados antes dos perfis de cliente não têm estas colunas."""
        existing = {row["name"] for row in self._db.execute("PRAGMA table_info(games)")}
        for name, kind in (("tags", "TEXT NOT NULL DEFAULT '[]'"), ("image", "TEXT")):
            if name not in existing:
                self._db.execute(f"ALTER TABLE games ADD COLUMN {name} {kind}")

    def close(self) -> None:
        self._db.close()

    def save(self, game: Game, now: datetime) -> None:
        """Atualiza o jogo e guarda a foto do dia. Rodar duas vezes no dia não duplica."""
        row = {
            "app_id": game.app_id,
            "name": game.name,
            "short_description": game.short_description,
            "coming_soon": int(game.coming_soon),
            "release_raw": game.release.raw,
            "has_demo": int(game.has_demo),
            "trailers": game.trailers,
            "screenshots": game.screenshots,
            "genres": to_json(game.genres),
            "developers": to_json(game.developers),
            "publishers": to_json(game.publishers),
            "descriptor_ids": to_json(game.descriptor_ids),
            "website": game.website,
            "followers": game.followers,
            "tags": to_json(game.tags),
            "image": game.image,
            "collected_at": now.isoformat(),
        }
        columns = ", ".join(row)
        values = ", ".join(f":{c}" for c in row)
        updates = ", ".join(f"{c} = excluded.{c}" for c in row if c not in ("app_id", "followers"))
        # Sem resposta da Steam, vale o último total conhecido. A foto do dia continua vazia.
        updates += ", followers = COALESCE(excluded.followers, games.followers)"
        with self._db:
            self._db.execute(
                f"INSERT INTO games ({columns}) VALUES ({values}) "
                f"ON CONFLICT(app_id) DO UPDATE SET {updates}",
                row,
            )
            self._db.execute(
                "INSERT INTO daily_snapshots VALUES (?, ?, ?, ?, ?) "
                "ON CONFLICT(app_id, day) DO UPDATE SET followers = excluded.followers, "
                "has_demo = excluded.has_demo, release_raw = excluded.release_raw",
                (
                    game.app_id,
                    now.date().isoformat(),
                    game.followers,
                    int(game.has_demo),
                    game.release.raw,
                ),
            )

    def is_fresh(self, app_id: int, now: datetime, max_age: timedelta) -> bool:
        row = self._db.execute(
            "SELECT collected_at FROM games WHERE app_id = ?", (app_id,)
        ).fetchone()
        return bool(row) and now - datetime.fromisoformat(row["collected_at"]) < max_age

    def games(self) -> list[Game]:
        return [self._to_game(r) for r in self._db.execute("SELECT * FROM games ORDER BY app_id")]

    def follower_history(self, app_id: int) -> list[tuple[date, int | None]]:
        rows = self._db.execute(
            "SELECT day, followers FROM daily_snapshots WHERE app_id = ? ORDER BY day", (app_id,)
        )
        return [(date.fromisoformat(r["day"]), r["followers"]) for r in rows]

    def replace_documents(self, app_id: int, documents: list[Document]) -> None:
        """Troca todos os textos do jogo de uma vez, para não sobrar texto antigo na busca."""
        with self._db:
            self._db.execute("DELETE FROM documents WHERE app_id = ?", (app_id,))
            self._db.executemany(
                "INSERT INTO documents VALUES (:doc_id, :app_id, :kind, :title, :url, :text)",
                [vars(d) for d in documents],
            )

    def documents(self) -> list[Document]:
        rows = self._db.execute("SELECT * FROM documents ORDER BY app_id, doc_id")
        return [Document(**dict(r)) for r in rows]

    def log_run(self, started_at: datetime, **counts: int) -> None:
        with self._db:
            self._db.execute(
                "INSERT INTO runs (started_at, found, saved, reused, skipped, failed) "
                "VALUES (:started_at, :found, :saved, :reused, :skipped, :failed)",
                {"started_at": started_at.isoformat(), **counts},
            )

    @staticmethod
    def _to_game(row: sqlite3.Row) -> Game:
        data = dict(row)
        data.pop("collected_at")
        release = parse_release_date(data.pop("release_raw"))
        for name in ("genres", "developers", "publishers", "descriptor_ids", "tags"):
            data[name] = tuple(json.loads(data[name]))
        game = Game(release=release, **data)
        return replace(game, coming_soon=bool(game.coming_soon), has_demo=bool(game.has_demo))
