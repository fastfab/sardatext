from __future__ import annotations

import pytest

from pipeline.sardatext.text import (
    clean_team_name,
    clean_text,
    is_allowed_short_name,
    make_short_name,
    normalize_key,
    parse_int,
    split_fixture,
)


def test_clean_text_removes_references_and_nbsp():
    assert clean_text("Cagliari[1]\xa0 ") == "Cagliari"
    assert clean_text("  C.O.S.   Sarrabus-Ogliastra  ") == "C.O.S. Sarrabus-Ogliastra"


def test_clean_team_name_removes_penalty():
    assert clean_team_name("Juve Stabia (-4)") == "Juve Stabia"
    assert clean_team_name("Sambenedettese (−2)") == "Sambenedettese"


def test_normalize_key_handles_punctuation_and_accents():
    assert normalize_key("C.O.S. Sarrabus-Ogliastra") == normalize_key(
        "COS Sarrabus Ogliastra"
    )
    assert normalize_key("Südtirol") == normalize_key("Sudtirol")
    assert normalize_key("Forlì") == normalize_key("Forli")


def test_make_short_name_uses_explicit_mapping():
    explicit = {"Vigor Campagnano": "VIGOR CAMP."}
    assert make_short_name("Vigor Campagnano", explicit) == "VIGOR CAMP."


def test_make_short_name_falls_back_to_significant_word():
    assert make_short_name("Polisportiva Ossese") == "OSSESE"
    assert make_short_name("Atletico Lodigiani") == "ATLETICO"


def test_parse_int_handles_unicode_minus():
    assert parse_int("−4") == -4
    assert parse_int(" 12 ") == 12


def test_split_fixture_uses_known_teams():
    known = {
        normalize_key("C.O.S. Sarrabus Ogliastra"),
        normalize_key("Anagni"),
        normalize_key("Cagliari"),
        normalize_key("Sassuolo"),
    }
    assert split_fixture("C.O.S. Sarrabus-Ogliastra-Anagni", known) == (
        "C.O.S. Sarrabus-Ogliastra",
        "Anagni",
    )
    assert split_fixture("Cagliari-Sassuolo", known) == ("Cagliari", "Sassuolo")


def test_split_fixture_without_dash_raises():
    with pytest.raises(ValueError):
        split_fixture("Cagliari Sassuolo", set())


def test_short_name_validation():
    assert is_allowed_short_name("VIGOR CAMP.")
    assert is_allowed_short_name("ATL. LODIG.")
    assert not is_allowed_short_name("ÀÈ")
    assert not is_allowed_short_name("SQUADRA TROPPO LUNGA")
