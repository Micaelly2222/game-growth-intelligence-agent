from dataclasses import dataclass, field
from datetime import date


@dataclass(frozen=True)
class ReleaseDate:
    """Data de lançamento como a Steam publica: às vezes é um dia, às vezes só o ano."""

    raw: str
    precision: str  # day, month, quarter, year ou unknown
    earliest: date | None = None


@dataclass(frozen=True)
class Game:
    app_id: int
    name: str
    short_description: str
    coming_soon: bool
    release: ReleaseDate
    has_demo: bool
    trailers: int
    screenshots: int
    genres: tuple[str, ...] = ()
    developers: tuple[str, ...] = ()
    publishers: tuple[str, ...] = ()
    descriptor_ids: tuple[int, ...] = ()
    website: str | None = None
    followers: int | None = None
    tags: tuple[str, ...] = ()
    image: str | None = None

    @property
    def store_url(self) -> str:
        return f"https://store.steampowered.com/app/{self.app_id}/"


@dataclass(frozen=True)
class Component:
    name: str
    points: float
    maximum: float
    reason: str


@dataclass(frozen=True)
class Score:
    total: float
    components: tuple[Component, ...] = field(default_factory=tuple)
    excluded_reason: str | None = None
