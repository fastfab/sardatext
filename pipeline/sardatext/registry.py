"""Risoluzione dei nomi di squadra tra fonti diverse."""

from __future__ import annotations

from dataclasses import dataclass, field
from difflib import get_close_matches

from .config import SARDINIAN_TEAMS, TEAM_ALIASES, TEAM_SHORT_NAMES
from .text import (
    clean_team_name,
    ensure_short_name,
    make_short_name,
    normalize_key,
)


class UnknownTeamError(ValueError):
    """La fonte contiene una squadra che non riusciamo a ricondurre."""


_ALIAS_BY_KEY: dict[str, str] = {
    normalize_key(alias): canonical for alias, canonical in TEAM_ALIASES.items()
}
_SHORT_BY_KEY: dict[str, str] = {
    normalize_key(name): short for name, short in TEAM_SHORT_NAMES.items()
}


def canonical_team_name(raw: str | None) -> str:
    """Nome canonico a partire da una variante della fonte."""
    name = clean_team_name(raw)
    if not name:
        return ""
    return _ALIAS_BY_KEY.get(normalize_key(name), name)


@dataclass
class TeamRegistry:
    """Conosce le squadre di una competizione e i loro nomi brevi."""

    competition_id: str
    known_names: list[str]
    _by_key: dict[str, str] = field(init=False, repr=False)
    _sardinian_keys: set[str] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._by_key = {normalize_key(name): name for name in self.known_names}
        self._sardinian_keys = {
            normalize_key(name) for name in SARDINIAN_TEAMS.get(self.competition_id, ())
        }

    @property
    def known_keys(self) -> set[str]:
        return set(self._by_key)

    def resolve(self, raw: str | None) -> str:
        """Riconduce un nome della fonte al nome canonico della classifica."""
        name = clean_team_name(raw)
        if not name:
            raise UnknownTeamError(f"nome squadra vuoto per {self.competition_id}")

        key = normalize_key(name)
        if key in self._by_key:
            return self._by_key[key]

        if key in _ALIAS_BY_KEY:
            canonical = _ALIAS_BY_KEY[key]
            canonical_key = normalize_key(canonical)
            if canonical_key in self._by_key:
                return self._by_key[canonical_key]
            return canonical

        # Fallback prudente per varianti non configurate (ad esempio una
        # squadra promossa che cambia denominazione). Non deve mascherare
        # errori grossolani: la soglia è alta.
        matches = get_close_matches(key, list(self._by_key), n=1, cutoff=0.9)
        if matches:
            return self._by_key[matches[0]]

        raise UnknownTeamError(
            f"squadra sconosciuta {name!r} nella competizione {self.competition_id}"
        )

    def short_name(self, name: str) -> str:
        key = normalize_key(name)
        short = _SHORT_BY_KEY.get(key)
        if short:
            return ensure_short_name(short)
        return ensure_short_name(make_short_name(name))

    def is_sardinian(self, name: str) -> bool:
        key = normalize_key(name)
        if key in self._sardinian_keys:
            return True
        canonical = _ALIAS_BY_KEY.get(key)
        if canonical:
            return normalize_key(canonical) in self._sardinian_keys
        return False
