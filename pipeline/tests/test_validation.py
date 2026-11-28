from __future__ import annotations

import json
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import pytest

from pipeline.build_snapshot import (
    build_snapshot,
    competition_from_parsed,
    parse_args,
    validate_competition,
    validate_parsed,
    validate_snapshot,
)
from pipeline.sardatext.config import COMPETITIONS_BY_ID
from pipeline.sardatext.dates import ROME
from pipeline.sardatext.errors import ValidationError
from pipeline.sardatext.model import (
    Round,
    Snapshot,
    competition_from_dict,
)
from pipeline.sardatext.sources.wikipedia import parse_wikipedia_html

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "wikipedia"
NOW = datetime(2026, 11, 27, 12, 0, tzinfo=ROME)


def _serie_a():
    data = json.loads((FIXTURES / "serie-a-2026-27.json").read_text(encoding="utf-8"))
    return parse_wikipedia_html(
        data["parse"]["text"], COMPETITIONS_BY_ID["serie-a"]
    )


def test_valid_parsed_passes():
    validate_parsed(_serie_a())


def test_missing_team_is_rejected():
    parsed = _serie_a()
    parsed.standings = parsed.standings[:-1]
    with pytest.raises(ValidationError, match="attese 20 squadre"):
        validate_parsed(parsed)


def test_wrong_goal_difference_is_rejected():
    parsed = _serie_a()
    parsed.standings[0] = replace(parsed.standings[0], goal_difference=999)
    with pytest.raises(ValidationError, match="differenza reti"):
        validate_parsed(parsed)


def test_invalid_short_name_is_rejected():
    parsed = _serie_a()
    parsed.standings[0] = replace(parsed.standings[0], short_name="NOME TROPPO LUNGO")
    with pytest.raises(ValidationError, match="nome breve"):
        validate_parsed(parsed)


def test_finished_match_without_score_is_rejected():
    parsed = _serie_a()
    last, _ = parsed.select_rounds()
    assert last is not None
    matches = list(last.matches)
    matches[0] = replace(matches[0], home_goals=None)
    parsed.rounds[last.number] = Round(last.number, tuple(matches))
    with pytest.raises(ValidationError, match="risultato mancante"):
        validate_parsed(parsed)


def test_competition_with_wrong_pages_is_rejected():
    parsed = _serie_a()
    competition = competition_from_parsed(parsed, NOW)
    competition.pages = {"results": 999}
    with pytest.raises(ValidationError, match="mappa pagine"):
        validate_competition(competition, COMPETITIONS_BY_ID["serie-a"])


def test_snapshot_missing_a_sardinian_team_is_rejected(tmp_path: Path):
    output = tmp_path / "snapshot.json"
    args = parse_args(
        ["--fixtures", "--today", "2026-11-27", "--output", str(output)]
    )
    payload = build_snapshot(args)

    snapshot = Snapshot(
        schema_version=payload["schemaVersion"],
        generated_at=payload["generatedAt"],
        season=payload["season"],
        stale=payload["stale"],
        competitions=[
            competition_from_dict(item) for item in payload["competitions"]
        ],
        sardinia=payload["sardinia"],
    )
    snapshot.sardinia["teams"] = [
        entry
        for entry in snapshot.sardinia["teams"]
        if entry["team"] != "Cagliari"
    ]
    with pytest.raises(ValidationError, match="manca 'Cagliari'"):
        validate_snapshot(snapshot)


def test_snapshot_with_wrong_schema_is_rejected(tmp_path: Path):
    output = tmp_path / "snapshot.json"
    args = parse_args(
        ["--fixtures", "--today", "2026-11-27", "--output", str(output)]
    )
    payload = build_snapshot(args)
    snapshot = Snapshot(
        schema_version=99,
        generated_at=payload["generatedAt"],
        season=payload["season"],
        stale=payload["stale"],
        competitions=[
            competition_from_dict(item) for item in payload["competitions"]
        ],
        sardinia=payload["sardinia"],
    )
    with pytest.raises(ValidationError, match="schemaVersion"):
        validate_snapshot(snapshot)
