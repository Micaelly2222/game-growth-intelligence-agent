"""Compara BM25, embeddings e a busca híbrida nas mesmas perguntas."""

import argparse

from evals.common import load_chunks, read_json, write_json
from game_growth.retrieval import MODES, FastEmbedder, SearchIndex


def measure(index: SearchIndex, questions: list[dict], mode: str) -> dict:
    positions = []
    for q in questions:
        hits = index.search(q["question"], app_id=q["app_id"], k=10, mode=mode)
        ids = [h.chunk.chunk_id for h in hits]
        positions.append(ids.index(q["chunk_id"]) + 1 if q["chunk_id"] in ids else None)
    total = len(questions)
    found = [p for p in positions if p]
    return {
        **{f"recall@{k}": round(sum(p <= k for p in found) / total, 3) for k in (1, 3, 5)},
        "mrr@10": round(sum(1 / p for p in found) / total, 3),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="data/games.db")
    args = parser.parse_args()
    chunks = load_chunks(args.db)
    questions = read_json("questions.json")
    known = {c.chunk_id for c in chunks}
    usable = [q for q in questions if q["chunk_id"] in known]

    index = SearchIndex(chunks, FastEmbedder())
    sizes = [sum(c.app_id == q["app_id"] for c in chunks) for q in usable]
    result = {
        "questions": len(usable),
        "missing_passages": len(questions) - len(usable),
        "chunks": len(chunks),
        "average_chunks_per_game": round(sum(sizes) / len(sizes), 1),
        "modes": {mode: measure(index, usable, mode) for mode in MODES},
    }
    write_json("results_retrieval.json", result)
    print(result)


if __name__ == "__main__":
    main()
