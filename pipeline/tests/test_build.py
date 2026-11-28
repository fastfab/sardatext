from __future__ import annotations

import json
from pathlib import Path

from pipeline.build_snapshot import build_snapshot, parse_args

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


def _build(tmp_path: Path, *extra: str, output_name: str = "snapshot.json") -> dict:
    output = tmp_path / output_name
    args = parse_args(
        [
            "--fixtures",
            "--today",
            "2026-11-27",
            "--output",
            str(output),
            *extra,
        ]
    )
    payload = build_snapshot(args)
    assert json.loads(output.read_text(encoding="utf-8")) == payload
    return payload


def _competition(payload: dict, competition_id: str) -> dict:
    return next(
        item for item in payload["competitions"] if item["id"] == competition_id
    )


def test_fixture_snapshot_contract(tmp_path: Path):
    payload = _build(tmp_path)

    assert payload["schemaVersion"] == 1
    assert payload["season"] == "2026/27"
    assert payload["generatedAt"] == "2026-11-27T12:00:00+01:00"
    assert payload["stale"] is False
    assert [item["id"] for item in payload["competitions"]] == [
        "serie-a",
        "serie-b",
        "serie-c-b",
        "serie-d-g",
    ]

    expected = {
        "serie-a": ("wikipedia", 20, 12, 13),
        "serie-b": ("wikipedia", 20, 13, 14),
        "serie-c-b": ("wikipedia", 20, 15, 16),
        "serie-d-g": ("diario", 18, 13, 14),
    }
    for competition_id, (source, teams, last, following) in expected.items():
        competition = _competition(payload, competition_id)
        assert competition["source"] == source
        assert competition["status"] == "ok"
        assert len(competition["standings"]) == teams
        assert competition["lastRound"]["number"] == last
        assert competition["nextRound"]["number"] == following

    for competition in payload["competitions"]:
        assert set(competition) >= {
            "id",
            "name",
            "shortName",
            "pages",
            "status",
            "source",
            "updatedAt",
            "standings",
            "lastRound",
            "nextRound",
        }
        for standing in competition["standings"]:
            assert set(standing) == {
                "rank",
                "team",
                "shortName",
                "played",
                "won",
                "drawn",
                "lost",
                "goalsFor",
                "goalsAgainst",
                "goalDifference",
                "points",
                "sardinian",
            }
        for round_item in (competition["lastRound"], competition["nextRound"]):
            if round_item is None:
                continue
            for match in round_item["matches"]:
                assert set(match) == {
                    "home",
                    "away",
                    "homeShort",
                    "awayShort",
                    "homeGoals",
                    "awayGoals",
                    "status",
                    "date",
                    "kickoff",
                }


def test_sardinia_payload(tmp_path: Path):
    payload = _build(tmp_path)
    teams = payload["sardinia"]["teams"]
    assert len(teams) == 7

    by_team = {entry["team"]: entry for entry in teams}
    cagliari = by_team["Cagliari"]
    assert cagliari["competitionId"] == "serie-a"
    assert cagliari["rank"] == 10
    assert cagliari["points"] == 16
    assert cagliari["lastMatch"]["text"] == "COMO-CAGLIARI 2-0"
    assert cagliari["lastMatch"]["outcome"] == "P"
    assert cagliari["lastMatch"]["date"] == "2026-11-21"
    assert cagliari["next"]["text"] == "CAGLIARI-MILAN"
    assert cagliari["next"]["date"] == "2026-11-30"

    torres = by_team["Torres"]
    assert torres["rank"] == 3
    assert torres["lastMatch"]["text"] == "TORRES-SPEZIA 1-1"
    assert torres["next"]["text"] == "RAVENNA-TORRES"

    for team in (
        "Budoni",
        "COS Sarrabus Ogliastra",
        "Latte Dolce",
        "Monastir",
        "Ossese",
    ):
        entry = by_team[team]
        assert entry["competitionId"] == "serie-d-g"
        assert entry["lastMatch"] is not None
        assert entry["next"] is not None


def test_diario_fixture_with_finished_base_round(tmp_path: Path):
    payload = _build(tmp_path, "--diario-round", "13")
    competition = _competition(payload, "serie-d-g")
    assert competition["lastRound"]["number"] == 13
    assert competition["nextRound"]["number"] == 14
    assert all(
        match["status"] == "finished"
        for match in competition["lastRound"]["matches"]
    )


def test_wikipedia_fallback_marks_dg_stale(tmp_path: Path):
    payload = _build(tmp_path, "--dg-source", "wikipedia")
    competition = _competition(payload, "serie-d-g")

    assert payload["stale"] is True
    assert competition["status"] == "stale"
    assert competition["source"] == "wikipedia-fallback"
    assert "Classifica ferma alla 11ª giornata" in competition["note"]
    assert competition["lastRound"]["number"] == 13
    assert competition["nextRound"]["number"] == 14


def test_previous_snapshot_is_used_when_every_source_fails(tmp_path: Path):
    first = _build(tmp_path, output_name="first.json")
    empty = tmp_path / "empty"
    empty.mkdir()

    second_path = tmp_path / "second.json"
    args = parse_args(
        [
            "--fixtures",
            "--fixtures-dir",
            str(empty),
            "--previous",
            str(tmp_path / "first.json"),
            "--today",
            "2026-11-28",
            "--output",
            str(second_path),
        ]
    )
    payload = build_snapshot(args)

    assert payload["stale"] is True
    assert payload["generatedAt"] == "2026-11-28T12:00:00+01:00"
    assert all(
        competition["status"] == "stale"
        for competition in payload["competitions"]
    )
    assert all(
        competition["updatedAt"] == "2026-11-27T12:00:00+01:00"
        for competition in payload["competitions"]
    )
    assert len(payload["sardinia"]["teams"]) == 7

    cagliari = next(
        entry
        for entry in payload["sardinia"]["teams"]
        if entry["team"] == "Cagliari"
    )
    assert cagliari["lastMatch"] == next(
        entry
        for entry in first["sardinia"]["teams"]
        if entry["team"] == "Cagliari"
    )["lastMatch"]
