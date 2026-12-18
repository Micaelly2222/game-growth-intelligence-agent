"""Busca híbrida: BM25 acha o termo exato, embeddings acham o sentido, RRF junta os dois."""

import math
import re
from collections import Counter
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from typing import Protocol

import numpy as np

from game_growth.documents import Chunk

MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
RRF_K = 60
MODES = ("bm25", "embeddings", "hybrid")
TOKEN = re.compile(r"\w+")


class Embedder(Protocol):
    def embed(self, texts: Sequence[str]) -> np.ndarray: ...


class FastEmbedder:
    def __init__(self, model: str = MODEL):
        from fastembed import TextEmbedding

        self._model = TextEmbedding(model)

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        return np.array(list(self._model.embed(list(texts))), dtype=np.float32)


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float


class BM25:
    def __init__(self, texts: Sequence[str], k1: float = 1.5, b: float = 0.75):
        self._counts = [Counter(tokenize(t)) for t in texts]
        lengths = np.array([sum(c.values()) for c in self._counts], dtype=float)
        average = lengths.mean() if len(lengths) else 1.0
        self._norm = k1 * (1 - b + b * lengths / max(average, 1.0))
        self._k1 = k1
        frequency = Counter(term for counts in self._counts for term in counts)
        total = len(texts)
        self._idf = {
            term: math.log(1 + (total - n + 0.5) / (n + 0.5)) for term, n in frequency.items()
        }

    def scores(self, query: str) -> np.ndarray:
        result = np.zeros(len(self._counts))
        for term in tokenize(query):
            idf = self._idf.get(term)
            if idf is None:
                continue
            tf = np.array([c[term] for c in self._counts], dtype=float)
            result += idf * tf * (self._k1 + 1) / (tf + self._norm)
        return result


class SearchIndex:
    def __init__(self, chunks: Sequence[Chunk], embedder: Embedder):
        self.chunks = list(chunks)
        self._embedder = embedder
        texts = [f"{c.title}. {c.text}" for c in self.chunks]
        self._bm25 = BM25(texts)
        self._vectors = _normalize(embedder.embed(texts)) if texts else np.zeros((0, 1))

    def search(
        self,
        query: str,
        app_id: int | None = None,
        k: int = 5,
        mode: str = "hybrid",
        kinds: Collection[str] | None = None,
    ) -> list[Hit]:
        if mode not in MODES:
            raise ValueError(f"modo desconhecido: {mode}")
        allowed = [
            i
            for i, c in enumerate(self.chunks)
            if app_id in (None, c.app_id) and (kinds is None or c.kind in kinds)
        ]
        if not allowed or not query.strip():
            return []

        rankings = []
        if mode in ("bm25", "hybrid"):
            scores = self._bm25.scores(query)
            rankings.append(_order([i for i in allowed if scores[i] > 0], scores))
        if mode in ("embeddings", "hybrid"):
            vector = _normalize(self._embedder.embed([query]))[0]
            rankings.append(_order(allowed, self._vectors @ vector))

        fused: Counter = Counter()
        for ranking in rankings:
            for position, index in enumerate(ranking, start=1):
                fused[index] += 1 / (RRF_K + position)
        best = sorted(fused.items(), key=lambda item: (-item[1], item[0]))[:k]
        return [Hit(self.chunks[i], score) for i, score in best]


def tokenize(text: str) -> list[str]:
    return TOKEN.findall(text.lower())


def _order(indexes: list[int], scores: np.ndarray) -> list[int]:
    return sorted(indexes, key=lambda i: (-scores[i], i))


def _normalize(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.where(norms == 0, 1, norms)
