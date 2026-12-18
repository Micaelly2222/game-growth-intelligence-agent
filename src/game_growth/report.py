"""Formato da resposta do agente e a checagem que decide o que chega ao usuário."""

import re
from typing import Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field

from game_growth.documents import Chunk

MIN_QUOTE_WORDS = 4
IDEAS = 3
LIMITS = {"strengths": 4, "audience_complaints": 3, "video_ideas": IDEAS}
PATCH_NOTES = re.compile(r"\b(patch|hotfix|bug ?fix(es)?|changelog)\b", re.IGNORECASE)
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


Part = TypeVar("Part", bound=BaseModel)
SECTIONS = ("strengths", "audience_complaints", "video_ideas")


# Lista fechada: é o único campo sem frase de apoio, então não pode aceitar texto livre
# vindo de uma página maliciosa.
Audience = Literal[
    "Action players",
    "Anime and visual novel fans",
    "Builders and tinkerers",
    "Casual players",
    "Comedy fans",
    "Competitive players",
    "Co-op players",
    "Cozy game fans",
    "Exploration fans",
    "Horror fans",
    "Puzzle fans",
    "Retro fans",
    "Roguelike fans",
    "RPG fans",
    "Simulation fans",
    "Story lovers",
    "Strategy players",
]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Finding(Strict):
    claim: str = Field(description="One short sentence about the game")
    quote: str = Field(description="Exact words copied from the source that support the claim")
    source_id: str = Field(description="id of the source the quote was copied from")


class VideoIdea(Strict):
    hook: str = Field(description="First line or first second of the video")
    shots: list[str] = Field(description="2 to 4 gameplay moments to record, in order")
    platform: Literal["TikTok", "Instagram Reels", "YouTube Shorts"]
    quote: str = Field(description="Exact words copied from the source that inspired the idea")
    source_id: str = Field(description="id of the source the quote was copied from")


class Strategy(Strict):
    """Parte escrita só com textos do próprio estúdio."""

    audience: list[Audience] = Field(
        min_length=1, max_length=3, description="1 to 3 groups of players who would enjoy it"
    )
    strengths: list[Finding] = Field(
        min_length=2, max_length=4, description="2 to 4 strengths of this game"
    )
    video_ideas: list[VideoIdea] = Field(
        min_length=IDEAS, max_length=IDEAS, description=f"Exactly {IDEAS} different ideas"
    )


class Complaints(Strict):
    """Parte escrita só com análises de outros jogos."""

    audience_complaints: list[Finding] = Field(
        max_length=3, description="0 to 3 complaints players have about similar games"
    )


class Draft(Strict):
    audience: list[Audience]
    strengths: list[Finding]
    audience_complaints: list[Finding]
    video_ideas: list[VideoIdea]


class Judgement(Strict):
    reason: str = Field(description="Few words comparing the statement with the quote")
    supported: bool


class Rejection(Strict):
    section: str
    text: str
    reason: str


class Verified(Strict):
    draft: Draft
    rejected: list[Rejection]

    @property
    def kept(self) -> int:
        return sum(len(getattr(self.draft, section)) for section in SECTIONS)


def entries(part: BaseModel) -> list[tuple[str, Finding | VideoIdea]]:
    return [(s, item) for s in SECTIONS for item in getattr(part, s, [])]


def headline(item: Finding | VideoIdea) -> str:
    return item.claim if isinstance(item, Finding) else item.hook


def verify(part: Part, evidence: dict[str, Chunk]) -> tuple[Part, list[Rejection]]:
    """Remove o que não tem uma frase real por trás. Aqui não há modelo, só comparação."""
    reasons, seen = [], set()
    for section, item in entries(part):
        reason = _problem(section, headline(item), item.quote, evidence.get(item.source_id))
        key = section, normalize(item.quote)
        if reason is None and key in seen:
            reason = "repeats the quote of another item"
        seen.add(key)
        reasons.append(reason)
    return remove(part, reasons)


def merge(first: Part, second: Part) -> Part:
    """Junta os itens aprovados das duas tentativas, sem repetir frase nem passar do limite."""
    kept: dict[str, list] = {}
    for section in (s for s in SECTIONS if hasattr(first, s)):
        kept[section], quotes = [], set()
        for item in [*getattr(first, section), *getattr(second, section)]:
            quote = normalize(item.quote)
            if quote not in quotes and len(kept[section]) < LIMITS[section]:
                quotes.add(quote)
                kept[section].append(item)
    return first.model_copy(update=kept)


def remove(part: Part, reasons: list[str | None]) -> tuple[Part, list[Rejection]]:
    kept: dict[str, list] = {s: [] for s in SECTIONS if hasattr(part, s)}
    rejected: list[Rejection] = []
    for (section, item), reason in zip(entries(part), reasons, strict=True):
        if reason:
            rejected.append(Rejection(section=section, text=headline(item), reason=reason))
        else:
            kept[section].append(item)
    return part.model_copy(update=kept), rejected


def _problem(section: str, text: str, quote: str, source: Chunk | None) -> str | None:
    if source is None:
        return "source was not retrieved in this run"
    # O que foi dito de outro jogo não pode virar qualidade nem cena deste.
    if (section == "audience_complaints") != (source.kind == "similar_review"):
        return "source is about the wrong game for this section"
    if section == "video_ideas" and PATCH_NOTES.search(source.title):
        return "patch notes are not a video idea"
    clean_quote = normalize(quote)
    if len(clean_quote.split()) < MIN_QUOTE_WORDS:
        return "quote is too short to support the claim"
    if clean_quote not in normalize(source.text):
        return "quote does not appear in the source"
    missing = set(NUMBER.findall(text)) - set(NUMBER.findall(f"{source.title} {source.text}"))
    if missing:
        return f"number not found in the source: {', '.join(sorted(missing))}"
    return None


def normalize(text: str) -> str:
    """Ignora diferenças de aspas, pontuação e maiúsculas, mas não de palavras."""
    return " ".join(re.findall(r"\w+", text.lower().replace("’", "'").replace("'", "")))
