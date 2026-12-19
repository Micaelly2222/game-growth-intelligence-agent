"""Preferências de um cliente: prazo, tamanho de estúdio e jogos de referência.

Sem perfil, vale a nota geral. Com perfil, os pesos continuam somando 100 e o motivo de cada
parte continua escrito, para o cliente entender por que um jogo subiu ou desceu.
"""

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Profile:
    first_day: int
    last_day: int
    min_followers: int
    max_followers: int
    reference_tags: frozenset[str] = frozenset()

    def __post_init__(self):
        if not 0 <= self.first_day <= self.last_day:
            raise ValueError("the release window is invalid")
        if not 0 <= self.min_followers <= self.max_followers:
            raise ValueError("the follower range is invalid")

    @classmethod
    def load(cls, path: str | Path) -> "Profile":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(
            first_day=data["release_in_days"][0],
            last_day=data["release_in_days"][1],
            min_followers=data["followers"][0],
            max_followers=data["followers"][1],
            reference_tags=frozenset(
                tag for tags in data.get("reference_games", {}).values() for tag in tags
            ),
        )
