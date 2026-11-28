from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

from pipeline.sardatext.config import COMPETITIONS_BY_ID
from pipeline.sardatext.sources.wikipedia import parse_wikipedia_html

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "wikipedia"


def _parse(filename: str, competition_id: str):
    data = json.loads((FIXTURES / filename).read_text(encoding="utf-8"))
    return parse_wikipedia_html(
        data["parse"]["text"], COMPETITIONS_BY_ID[competition_id]
    )


def test_serie_a_standings_and_rounds():
    parsed = _parse("serie-a-2026-27.json", "serie-a")
    assert len(parsed.standings) == 20
    assert len(parsed.rounds) == 38
    assert max(parsed.rounds) == 38

    cagliari = next(item for item in parsed.standings if item.team == "Cagliari")
    assert cagliari.rank == 10
    assert cagliari.points == 16
    assert cagliari.played == 12
    assert cagliari.sardinian is True

    last, following = parsed.select_rounds()
    assert last is not None and last.number == 12
    assert following is not None and following.number == 13
    assert all(match.status == "finished" for match in last.matches)
    assert all(match.status == "scheduled" for match in following.matches)


def test_serie_a_next_cagliari_kickoff():
    parsed = _parse("serie-a-2026-27.json", "serie-a")
    _, following = parsed.select_rounds()
    match = next(
        item
        for item in following.matches
        if item.home == "Cagliari" and item.away == "Milan"
    )
    assert match.date == "2026-11-30"
    assert match.kickoff == "2026-11-30T20:45:00+01:00"


def test_serie_b_penalty_is_not_in_team_name_and_no_phantom_rounds():
    parsed = _parse("serie-b-2026-27.json", "serie-b")
    assert len(parsed.standings) == 20
    assert len(parsed.rounds) == 38
    assert max(parsed.rounds) == 38

    stabia = next(item for item in parsed.standings if item.team == "Juve Stabia")
    assert "(" not in stabia.team
    assert stabia.points == 12
    assert 3 * stabia.won + stabia.drawn == 16  # penalizzazione di 4 punti

    last, following = parsed.select_rounds()
    assert last is not None and last.number == 13
    assert following is not None and following.number == 14


def test_serie_c_girone_b_shared_third_place():
    parsed = _parse("serie-c-2026-27.json", "serie-c-b")
    assert len(parsed.standings) == 20
    assert len(parsed.rounds) == 38

    third = [item for item in parsed.standings if item.rank == 3]
    assert {item.team for item in third} == {"Pescara", "Torres"}
    assert all(item.points == 26 for item in third)

    torres = next(item for item in parsed.standings if item.team == "Torres")
    assert torres.sardinian is True

    last, following = parsed.select_rounds()
    assert last is not None and last.number == 15
    assert following is not None and following.number == 16


def test_serie_d_g_wikipedia_fallback():
    base = COMPETITIONS_BY_ID["serie-d-g"]
    config = replace(
        base,
        wikipedia_page=base.fallback_wikipedia_page,
        wikipedia_section=base.fallback_wikipedia_section,
    )
    data = json.loads((FIXTURES / "serie-d-2026-27.json").read_text(encoding="utf-8"))
    parsed = parse_wikipedia_html(data["parse"]["text"], config)

    assert len(parsed.standings) == 18
    assert len(parsed.rounds) == 34
    assert max(item.played for item in parsed.standings) == 11

    last, following = parsed.select_rounds()
    assert last is not None and last.number == 13
    assert following is not None and following.number == 14

    sardinian = {item.team for item in parsed.standings if item.sardinian}
    assert sardinian == {
        "Budoni",
        "COS Sarrabus Ogliastra",
        "Latte Dolce",
        "Monastir",
        "Ossese",
    }


def test_all_parsed_rounds_have_the_expected_number_of_matches():
    for competition_id, filename, expected in (
        ("serie-a", "serie-a-2026-27.json", 10),
        ("serie-b", "serie-b-2026-27.json", 10),
        ("serie-c-b", "serie-c-2026-27.json", 10),
    ):
        parsed = _parse(filename, competition_id)
        for number, round_item in parsed.rounds.items():
            assert len(round_item.matches) == expected, (
                competition_id,
                number,
            )
