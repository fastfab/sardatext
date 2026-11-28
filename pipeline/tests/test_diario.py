from __future__ import annotations

from pathlib import Path

import pytest

from pipeline.sardatext.config import COMPETITIONS_BY_ID
from pipeline.sardatext.errors import ParseError, SourceError
from pipeline.sardatext.sources.diario import (
    absolute_round_number,
    load_diario_competition,
    next_round,
    parse_diario_html,
    previous_rounds,
)

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "diario"
CONFIG = COMPETITIONS_BY_ID["serie-d-g"]


def _html(round_number: int) -> str:
    return (FIXTURES / f"serie-d-g-2026-27-round-{round_number}.html").read_text(
        encoding="utf-8"
    )


def test_parse_round_14_metadata_and_scheduled_matches():
    page = parse_diario_html(_html(14), CONFIG)
    assert page.leg == "Andata"
    assert page.leg_number == 14
    assert page.absolute_number == 14
    assert page.date is not None and page.date.isoformat() == "2026-11-29"

    parsed = page.parsed
    assert len(parsed.standings) == 18
    matches = parsed.rounds[14].matches
    assert len(matches) == 9
    assert all(match.status == "scheduled" for match in matches)
    assert all(match.date == "2026-11-29" for match in matches)
    assert all(match.kickoff is None for match in matches)

    monastir = next(item for item in parsed.standings if item.team == "Monastir")
    assert monastir.rank == 2
    assert monastir.points == 23
    assert monastir.played == 13
    assert monastir.short_name == "MONASTIR"

    sardinian = {item.team for item in parsed.standings if item.sardinian}
    assert sardinian == {
        "Budoni",
        "COS Sarrabus Ogliastra",
        "Latte Dolce",
        "Monastir",
        "Ossese",
    }


def test_parse_round_13_has_results():
    page = parse_diario_html(_html(13), CONFIG)
    assert page.leg_number == 13
    assert page.date is not None and page.date.isoformat() == "2026-11-22"

    matches = page.parsed.rounds[13].matches
    assert len(matches) == 9
    assert all(match.status == "finished" for match in matches)
    assert all(match.home_goals is not None for match in matches)

    albalonga = next(
        match
        for match in matches
        if match.home == "Albalonga" and match.away == "Gelbison"
    )
    assert (albalonga.home_goals, albalonga.away_goals) == (4, 1)


def test_diario_aliases_and_short_names():
    parsed = parse_diario_html(_html(14), CONFIG).parsed
    by_team = {item.team: item for item in parsed.standings}
    assert by_team["Sarnese"].short_name == "SARNESE"
    assert by_team["Vigor Campagnano"].short_name == "VIGOR CAMP."
    assert by_team["COS Sarrabus Ogliastra"].short_name == "COS"
    assert by_team["Atletico Lodigiani"].short_name == "ATL. LODIG."


def test_round_navigation_helpers():
    assert absolute_round_number("Andata", 14, 18) == 14
    assert absolute_round_number("Ritorno", 1, 18) == 18
    assert absolute_round_number("Ritorno", 17, 18) == 34

    assert previous_rounds("Andata", 14, 18, 3) == [
        ("Andata", 13),
        ("Andata", 12),
        ("Andata", 11),
    ]
    assert previous_rounds("Ritorno", 1, 18, 2) == [
        ("Andata", 17),
        ("Andata", 16),
    ]
    assert next_round("Andata", 17, 18) == ("Ritorno", 1)
    assert next_round("Ritorno", 17, 18) is None


def _reader(base_round: int):
    def fetch(url: str, *, timeout: int = 30) -> str:
        if url.rstrip("/").endswith("Serie%20D/G"):
            return _html(base_round)
        if url.endswith(f"/{base_round}/Andata"):
            return _html(base_round)
        for number in (13, 14):
            if url.endswith(f"/{number}/Andata"):
                return _html(number)
        raise SourceError(f"pagina non disponibile: {url}")

    return fetch


def test_load_diario_uses_previous_round_for_last_results():
    parsed = load_diario_competition(None, CONFIG, fetch_page=_reader(14))
    assert set(parsed.rounds) == {13, 14}
    last, following = parsed.select_rounds()
    assert last is not None and last.number == 13
    assert following is not None and following.number == 14
    assert len(parsed.standings) == 18


def test_load_diario_fetches_next_round_when_base_is_finished():
    parsed = load_diario_competition(None, CONFIG, fetch_page=_reader(13))
    assert set(parsed.rounds) == {13, 14}
    last, following = parsed.select_rounds()
    assert last is not None and last.number == 13
    assert following is not None and following.number == 14


def test_parse_empty_page_raises():
    with pytest.raises(ParseError):
        parse_diario_html("<html><head><title>x</title></head></html>", CONFIG)
