from __future__ import annotations

import pytest

from pipeline.sardatext.registry import (
    TeamRegistry,
    UnknownTeamError,
    canonical_team_name,
)


SERIE_D_TEAMS = [
    "Sarnese",
    "Trastevere",
    "Monastir",
    "Albalonga",
    "Vigor Campagnano",
    "UniPomezia",
    "Anzio",
    "Aranova",
    "Afragolese",
    "Paganese",
    "Ossese",
    "Anagni",
    "Budoni",
    "Venafro",
    "COS Sarrabus Ogliastra",
    "Gelbison",
    "Latte Dolce",
    "Atletico Lodigiani",
]


@pytest.fixture
def registry() -> TeamRegistry:
    return TeamRegistry("serie-d-g", SERIE_D_TEAMS)


def test_canonical_team_name_resolves_diario_aliases():
    assert canonical_team_name("Sarnese 1926") == "Sarnese"
    assert canonical_team_name("Monastir 1983") == "Monastir"
    assert canonical_team_name("C.O.S. Sarrabus-Ogliastra") == "COS Sarrabus Ogliastra"
    assert canonical_team_name("Polisportiva Ossese") == "Ossese"
    assert canonical_team_name("Città di Anagni") == "Anagni"


def test_registry_resolves_and_flags_sardinian_teams(registry: TeamRegistry):
    assert registry.resolve("Sarnese 1926") == "Sarnese"
    assert registry.resolve("C.O.S. Sarrabus-Ogliastra") == "COS Sarrabus Ogliastra"
    assert registry.is_sardinian("Monastir") is True
    assert registry.is_sardinian("Ossese") is True
    assert registry.is_sardinian("Sarnese") is False


def test_registry_short_names(registry: TeamRegistry):
    assert registry.short_name("Vigor Campagnano") == "VIGOR CAMP."
    assert registry.short_name("Latte Dolce") == "LATTE D."
    assert registry.short_name("COS Sarrabus Ogliastra") == "COS"
    assert registry.short_name("Atletico Lodigiani") == "ATL. LODIG."


def test_registry_unknown_team_raises(registry: TeamRegistry):
    with pytest.raises(UnknownTeamError):
        registry.resolve("Squadra Inventata")


def test_sudtirol_alias():
    assert canonical_team_name("Sudtirol") == "Südtirol"
    assert canonical_team_name("Südtirol") == "Südtirol"
