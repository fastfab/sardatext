from __future__ import annotations

from datetime import date, datetime, time

from pipeline.sardatext.dates import (
    ROME,
    iso_kickoff,
    iso_now,
    parse_dmy,
    parse_italian_date,
    parse_time,
)


def test_parse_italian_date_infers_season_year():
    assert parse_italian_date("29 nov.", 2026) == date(2026, 11, 29)
    assert parse_italian_date("1º nov.", 2026) == date(2026, 11, 1)
    assert parse_italian_date("4 apr.", 2026) == date(2027, 4, 4)
    assert parse_italian_date("9 gen.", 2026) == date(2027, 1, 9)


def test_parse_italian_date_returns_none_for_unknown():
    assert parse_italian_date("domenica", 2026) is None
    assert parse_italian_date(None, 2026) is None


def test_parse_time():
    assert parse_time("20:45") == time(20, 45)
    assert parse_time("Calcio d'inizio 18:30") == time(18, 30)
    assert parse_time("-") is None


def test_parse_dmy():
    assert parse_dmy("29/11/2026") == date(2026, 11, 29)
    assert parse_dmy("31/02/2026") is None


def test_iso_kickoff_uses_rome_offset():
    assert (
        iso_kickoff(date(2026, 11, 29), time(18, 0))
        == "2026-11-29T18:00:00+01:00"
    )
    assert (
        iso_kickoff(date(2027, 6, 6), time(18, 0))
        == "2027-06-06T18:00:00+02:00"
    )
    assert iso_kickoff(date(2026, 11, 29), None) is None


def test_iso_now_is_deterministic():
    moment = datetime(2026, 11, 27, 12, 0, tzinfo=ROME)
    assert iso_now(moment) == "2026-11-27T12:00:00+01:00"
