"""Textos públicos de cada jogo, limpos e divididos em trechos com identificador próprio."""

import html
import re
from dataclasses import dataclass

from bs4 import BeautifulSoup

BBCODE = re.compile(r"\[/?[a-zA-Z*][^\]]{0,300}\]")
STEAM_IMAGE = re.compile(r"\{STEAM_CLAN_IMAGE\}\S*")
URL = re.compile(r"https?://\S+")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")

MAX_CHARS = 700
MIN_REVIEW_CHARS = 60
MAX_REVIEW_CHARS = 1_500


@dataclass(frozen=True)
class Document:
    doc_id: str
    app_id: int
    kind: str  # store, news ou similar_review
    title: str
    url: str
    text: str


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    app_id: int
    kind: str
    title: str
    url: str
    text: str


def clean_text(raw: str) -> str:
    text = STEAM_IMAGE.sub(" ", BBCODE.sub(" ", raw or ""))
    if "<" in text:
        text = BeautifulSoup(text, "html.parser").get_text(" ")
    text = URL.sub(" ", html.unescape(text))
    return re.sub(r"\s+", " ", text).strip()


def store_document(app_id: int, data: dict) -> Document | None:
    short = clean_text(data.get("short_description", ""))
    about = clean_text(data.get("about_the_game", ""))
    text = about if short and short in about else f"{short} {about}".strip()
    if not text:
        return None
    url = f"https://store.steampowered.com/app/{app_id}/"
    return Document(f"store-{app_id}", app_id, "store", f"{data['name']} store page", url, text)


def news_documents(app_id: int, payload: dict) -> list[Document]:
    items = (payload.get("appnews") or {}).get("newsitems") or []
    documents = []
    for item in items:
        text = clean_text(item.get("contents", ""))
        if text:
            documents.append(
                Document(
                    f"news-{item['gid']}",
                    app_id,
                    "news",
                    clean_text(item["title"]),
                    item["url"],
                    text,
                )
            )
    return documents


def similar_review_documents(
    app_id: int, similar_id: int, similar_name: str, payload: dict
) -> list[Document]:
    """Análises negativas de um jogo parecido, com o nome dele no título.

    As positivas ficam de fora: nelas o modelo lia elogio como reclamação.
    O perfil de quem escreveu não é salvo.
    """
    reviews = (payload.get("response") or {}).get("reviews") or []
    url = f"https://steamcommunity.com/app/{similar_id}/reviews/"
    documents = []
    for review in reviews:
        text = clean_text(review.get("review", ""))[:MAX_REVIEW_CHARS]
        if review.get("voted_up") or len(text) < MIN_REVIEW_CHARS:
            continue
        documents.append(
            Document(
                f"similar-{app_id}-{review['recommendationid']}",
                app_id,
                "similar_review",
                f"Negative review of the similar game {similar_name}",
                url,
                text,
            )
        )
    return documents


def split(document: Document, max_chars: int = MAX_CHARS) -> list[Chunk]:
    """Divide em frases, repetindo a última no trecho seguinte para não perder o contexto."""
    parts: list[str] = []
    current: list[str] = []
    for sentence in _sentences(document.text, max_chars):
        if current and len(" ".join([*current, sentence])) > max_chars:
            parts.append(" ".join(current))
            last = current[-1]
            current = [last] if len(last) + len(sentence) < max_chars else []
        current.append(sentence)
    if current:
        parts.append(" ".join(current))
    return [
        Chunk(
            f"{document.doc_id}#{i}",
            document.app_id,
            document.kind,
            document.title,
            document.url,
            part,
        )
        for i, part in enumerate(parts)
    ]


def _sentences(text: str, max_chars: int) -> list[str]:
    sentences = []
    for sentence in SENTENCE_END.split(text):
        while len(sentence) > max_chars:
            cut = sentence.rfind(" ", 0, max_chars)
            cut = cut if cut > 0 else max_chars
            sentences.append(sentence[:cut])
            sentence = sentence[cut:].strip()
        if sentence:
            sentences.append(sentence)
    return sentences
