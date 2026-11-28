from __future__ import annotations

from pipeline.sardatext.model import (
    Competition,
    Match,
    ParsedCompetition,
    Round,
    Standing,
    competition_from_dict,
    find_last_match,
    find_next_match,
    last_match_payload,
    next_match_payload,
)


class _Config:
    id = "test"


def _match(
    home: str,
    away: str,
    *,
    status: str,
    date: str | None = None,
    home_goals: int | None = None,
    away_goals: int | None = None,
) -> Match:
    return Match(
        home=home,
        away=away,
        home_short=home.upper(),
        away_short=away.upper(),
        home_goals=home_goals,
        away_goals=away_goals,
        status=status,
        date=date,
    )


def _parsed(rounds: dict[int, Round]) -> ParsedCompetition:
    return ParsedCompetition(
        config=_Config(),
        standings=[],
        rounds=rounds,
        source="test",
    )


def test_select_rounds_during_split_round():
    rounds = {
        1: Round(
            1,
            (
                _match(
                    "A",
                    "B",
                    status="finished",
                    date="2026-11-01",
                    home_goals=1,
                    away_goals=0,
                ),
            ),
        ),
        2: Round(
            2,
            (
                _match(
                    "A",
                    "C",
                    status="finished",
                    date="2026-11-08",
                    home_goals=2,
                    away_goals=2,
                ),
                _match("B", "D", status="scheduled", date="2026-11-09"),
            ),
        ),
    }
    last, following = _parsed(rounds).select_rounds()
    assert last is not None and last.number == 2
    assert following is not None and following.number == 2


def test_select_rounds_after_complete_round():
    rounds = {
        3: Round(
            3,
            (
                _match(
                    "A",
                    "B",
                    status="finished",
                    date="2026-11-22",
                    home_goals=1,
                    away_goals=0,
                ),
            ),
        ),
        4: Round(4, (_match("A", "C", status="scheduled", date="2026-11-29"),)),
    }
    last, following = _parsed(rounds).select_rounds()
    assert last is not None and last.number == 3
    assert following is not None and following.number == 4


def test_find_last_match_uses_date_not_only_round_number():
    rounds = {
        10: Round(
            10,
            (
                _match(
                    "A",
                    "B",
                    status="finished",
                    date="2026-12-20",
                    home_goals=2,
                    away_goals=1,
                ),
            ),
        ),
        13: Round(
            13,
            (
                _match(
                    "A",
                    "C",
                    status="finished",
                    date="2026-11-22",
                    home_goals=0,
                    away_goals=0,
                ),
            ),
        ),
    }
    result = find_last_match(rounds, "A")
    assert result is not None
    round_item, match = result
    assert round_item.number == 10
    assert match.away == "B"


def test_find_next_match_uses_date_not_only_round_number():
    rounds = {
        10: Round(
            10,
            (_match("A", "B", status="postponed", date="2026-12-20"),),
        ),
        14: Round(
            14,
            (_match("A", "C", status="scheduled", date="2026-11-29"),),
        ),
    }
    result = find_next_match(rounds, "A")
    assert result is not None
    round_item, match = result
    assert round_item.number == 14
    assert match.away == "C"


def test_last_match_payload_home_and_away():
    round_item = Round(
        13,
        (
            _match(
                "Cagliari",
                "Milan",
                status="finished",
                date="2026-11-22",
                home_goals=2,
                away_goals=1,
            ),
        ),
    )
    match = round_item.matches[0]

    home = last_match_payload(round_item, match, "Cagliari")
    assert home is not None
    assert home["venue"] == "home"
    assert home["opponent"] == "Milan"
    assert home["outcome"] == "V"
    assert home["score"] == "2-1"
    assert home["text"] == "CAGLIARI-MILAN 2-1"

    away = last_match_payload(round_item, match, "Milan")
    assert away is not None
    assert away["venue"] == "away"
    assert away["opponent"] == "Cagliari"
    assert away["outcome"] == "P"


def test_next_match_payload_venue():
    round_item = Round(
        14,
        (_match("Cagliari", "Milan", status="scheduled", date="2026-11-30"),),
    )
    match = round_item.matches[0]

    home = next_match_payload(round_item, match, "Cagliari")
    assert home["venue"] == "home"
    assert home["teamShort"] == "CAGLIARI"
    assert home["opponentShort"] == "MILAN"

    away = next_match_payload(round_item, match, "Milan")
    assert away["venue"] == "away"
    assert away["teamShort"] == "MILAN"
    assert away["opponentShort"] == "CAGLIARI"


def test_competition_dict_round_trip():
    competition = Competition(
        id="serie-a",
        name="SERIE A",
        short_name="SERIE A",
        pages={"results": 202},
        status="ok",
        source="wikipedia",
        updated_at="2026-11-27T12:00:00+01:00",
        standings=[
            Standing(
                rank=1,
                team="Cagliari",
                short_name="CAGLIARI",
                played=12,
                won=5,
                drawn=1,
                lost=6,
                goals_for=16,
                goals_against=18,
                goal_difference=-2,
                points=16,
                sardinian=True,
            )
        ],
        last_round=Round(
            12,
            (
                _match(
                    "Cagliari",
                    "Milan",
                    status="finished",
                    date="2026-11-22",
                    home_goals=2,
                    away_goals=1,
                ),
            ),
        ),
        next_round=Round(
            13,
            (
                _match(
                    "Juventus",
                    "Cagliari",
                    status="scheduled",
                    date="2026-11-30",
                ),
            ),
        ),
    )
    restored = competition_from_dict(competition.to_dict())
    assert restored.id == competition.id
    assert restored.standings == competition.standings
    assert restored.last_round == competition.last_round
    assert restored.next_round == competition.next_round
