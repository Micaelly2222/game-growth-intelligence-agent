import json
import random
from pathlib import Path

from game_growth.documents import Chunk, split
from game_growth.storage import Storage

ROOT = Path(__file__).parent
SEED = 7


def load_chunks(db: str) -> list[Chunk]:
    storage = Storage(db)
    chunks = [c for d in storage.documents() for c in split(d)]
    storage.close()
    return chunks


def sample_by_game(chunks: list[Chunk], size: int) -> list[Chunk]:
    """Sorteio alternando os jogos, para um jogo com muito texto não dominar a avaliação."""
    rng = random.Random(SEED)
    groups: dict[int, list[Chunk]] = {}
    for chunk in chunks:
        if len(chunk.text) >= 150:
            groups.setdefault(chunk.app_id, []).append(chunk)
    for group in groups.values():
        rng.shuffle(group)
    picked: list[Chunk] = []
    while len(picked) < size and any(groups.values()):
        for group in groups.values():
            if group and len(picked) < size:
                picked.append(group.pop())
    return picked


def write_json(name: str, value) -> None:
    text = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    (ROOT / name).write_text(text, encoding="utf-8")


def read_json(name: str):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))
