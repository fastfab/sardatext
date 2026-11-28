"""Parser di Diario Sportivo Sardegna per la Serie D Girone G.

La pagina di una giornata contiene due tabelle:

- ``tab_classifica``: classifica completa aggiornata;
- ``tab_partitegiornata``: le nove partite della giornata.

Diario non espone l'orario di inizio nelle tabelle, quindi lo snapshot usa
solo la data. Le giornate di ritorno sono numerate da 1: la giornata assoluta
è ``numero + (squadre - 1)``.
"""

from __future__ import annotations

import logging
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date
from urllib.parse import quote

from bs4 import BeautifulSoup

from ..config import (
    DIARIO_ORIGIN,
    DIARIO_SEASON_PATH,
    CompetitionConfig,
)
from ..dates import parse_dmy
from ..errors import ParseError, SourceError
from ..http import get_text
from ..model import Match, ParsedCompetition, Round, Standing
from ..registry import TeamRegistry, canonical_team_name
from ..text import clean_team_name, clean_text, normalize_key, parse_int

logger = logging.getLogger(__name__)

_TITLE_RE = re.compile(
    r"giornata\s+(\d{1,2})\s+(andata|ritorno)\s+del\s+"
    r"(\d{1,2}/\d{1,2}/\d{4})",
    re.IGNORECASE,
)
_SCORE_RE = re.compile(r"(\d{1,2})\s*[-–—]\s*(\d{1,2})")
_POSTPONED_RE = re.compile(r"rinv|sosp|annull", re.IGNORECASE)


@dataclass(frozen=True)
class DiarioPage:
    """Una singola giornata letta da Diario Sportivo."""

    leg: str
    leg_number: int
    absolute_number: int
    date: date | None
    parsed: ParsedCompetition


def normalize_leg(value: str | None) -> str:
    if value is None:
        raise ParseError("Diario: leg (Andata/Ritorno) mancante")
    text = value.strip().lower()
    if text == "andata":
        return "Andata"
    if text == "ritorno":
        return "Ritorno"
    raise ParseError(f"Diario: leg non valido {value!r}")


def absolute_round_number(leg: str, number: int, expected_teams: int) -> int:
    """Numero di giornata assoluto (1-34 per un girone a 18 squadre)."""
    if leg == "Andata":
        return number
    return number + (expected_teams - 1)


def diario_url(
    config: CompetitionConfig,
    leg: str | None = None,
    number: int | None = None,
) -> str:
    """URL della pagina base o di una giornata specifica."""
    competition_path = config.diario_path or "Serie D/G"
    url = (
        f"{DIARIO_ORIGIN}/classifiche-e-risultati/"
        f"{DIARIO_SEASON_PATH}/{quote(competition_path, safe='/')}"
    )
    if leg is not None and number is not None:
        url = f"{url}/{number}/{normalize_leg(leg)}"
    return url


def fetch_diario_page(session, url: str, *, timeout: int = 30) -> str:
    try:
        return get_text(session, url, timeout=timeout)
    except Exception as exc:  # requests espone eccezioni diverse
        raise SourceError(f"Diario: impossibile scaricare {url}: {exc}") from exc


def _page_metadata(
    soup: BeautifulSoup,
    *,
    leg: str | None,
    number: int | None,
) -> tuple[str, int, date | None]:
    title = ""
    title_tag = soup.find("title")
    if title_tag:
        title = title_tag.get_text(" ", strip=True)

    match = _TITLE_RE.search(title)
    if match:
        parsed_number = int(match.group(1))
        parsed_leg = normalize_leg(match.group(2))
        parsed_date = parse_dmy(match.group(3))
        if leg is not None and normalize_leg(leg) != parsed_leg:
            raise ParseError(
                f"Diario: atteso {leg}, la pagina dichiara {parsed_leg}"
            )
        if number is not None and number != parsed_number:
            raise ParseError(
                f"Diario: attesa giornata {number}, la pagina dichiara {parsed_number}"
            )
        if parsed_date is None:
            raise ParseError(f"Diario: data non valida nel titolo {title!r}")
        return parsed_leg, parsed_number, parsed_date

    if leg is None or number is None:
        raise ParseError(
            "Diario: impossibile leggere giornata e data dal titolo della pagina"
        )
    return normalize_leg(leg), number, None


def _parse_standings(
    soup: BeautifulSoup, config: CompetitionConfig
) -> tuple[list[Standing], TeamRegistry]:
    table = soup.find("table", class_="tab_classifica")
    if table is None:
        raise ParseError("Diario: tabella tab_classifica non trovata")

    raw: list[dict] = []
    for row in table.find_all("tr"):
        pos_cell = row.find("td", class_="posizione")
        team_cell = row.find("td", class_="nomesquadra")
        points_cell = row.find("td", class_="punteggio")
        if pos_cell is None or team_cell is None or points_cell is None:
            continue

        totals = row.find_all("td", class_="totali")
        if len(totals) < 6:
            raise ParseError(
                "Diario: riga di classifica senza le sei colonne totali"
            )

        team = canonical_team_name(team_cell.get_text(" ", strip=True))
        if not team:
            continue
        try:
            goals_for = parse_int(totals[4].get_text(" ", strip=True))
            goals_against = parse_int(totals[5].get_text(" ", strip=True))
            raw.append(
                {
                    "rank": parse_int(pos_cell.get_text(" ", strip=True)),
                    "team": team,
                    "played": parse_int(totals[0].get_text(" ", strip=True)),
                    "won": parse_int(totals[1].get_text(" ", strip=True)),
                    "drawn": parse_int(totals[2].get_text(" ", strip=True)),
                    "lost": parse_int(totals[3].get_text(" ", strip=True)),
                    "goals_for": goals_for,
                    "goals_against": goals_against,
                    "goal_difference": goals_for - goals_against,
                    "points": parse_int(points_cell.get_text(" ", strip=True)),
                }
            )
        except ValueError as exc:
            raise ParseError(
                f"Diario: riga di classifica non valida per {team!r}"
            ) from exc

    if len(raw) != config.expected_teams:
        raise ParseError(
            f"Diario: attese {config.expected_teams} squadre, trovate {len(raw)}"
        )

    keys = [normalize_key(item["team"]) for item in raw]
    duplicates = [key for key, count in Counter(keys).items() if count > 1]
    if duplicates:
        raise ParseError(f"Diario: squadre duplicate in classifica: {duplicates}")

    registry = TeamRegistry(config.id, [item["team"] for item in raw])
    standings = [
        Standing(
            **item,
            short_name=registry.short_name(item["team"]),
            sardinian=registry.is_sardinian(item["team"]),
        )
        for item in raw
    ]
    return standings, registry


def _parse_matches(
    soup: BeautifulSoup,
    config: CompetitionConfig,
    registry: TeamRegistry,
    match_date: date | None,
) -> tuple[Match, ...]:
    table = soup.find("table", class_="tab_partitegiornata")
    if table is None:
        raise ParseError("Diario: tabella tab_partitegiornata non trovata")

    matches: list[Match] = []
    for row in table.find_all("tr"):
        home_cell = row.find("td", class_="casa")
        away_cell = row.find("td", class_="fuoricasa")
        result_cell = row.find("td", class_="risultato")
        if home_cell is None or away_cell is None:
            continue

        home = registry.resolve(home_cell.get_text(" ", strip=True))
        away = registry.resolve(away_cell.get_text(" ", strip=True))
        if normalize_key(home) == normalize_key(away):
            raise ParseError(f"Diario: squadre uguali in {home!r}-{away!r}")

        result = clean_text(result_cell.get_text(" ", strip=True)) if result_cell else ""
        score = _SCORE_RE.search(result)
        if score:
            home_goals = int(score.group(1))
            away_goals = int(score.group(2))
            status = "finished"
        else:
            home_goals = None
            away_goals = None
            status = "postponed" if _POSTPONED_RE.search(result) else "scheduled"

        matches.append(
            Match(
                home=home,
                away=away,
                home_short=registry.short_name(home),
                away_short=registry.short_name(away),
                home_goals=home_goals,
                away_goals=away_goals,
                status=status,
                date=match_date.isoformat() if match_date else None,
                kickoff=None,
            )
        )

    if len(matches) != config.expected_matches:
        raise ParseError(
            f"Diario: attese {config.expected_matches} partite, "
            f"trovate {len(matches)}"
        )

    counts = Counter(
        [normalize_key(match.home) for match in matches]
        + [normalize_key(match.away) for match in matches]
    )
    expected = set(registry.known_keys)
    if set(counts) != expected or any(count != 1 for count in counts.values()):
        raise ParseError(
            "Diario: la giornata non contiene esattamente una partita per squadra"
        )

    return tuple(matches)


def parse_diario_html(
    html: str,
    config: CompetitionConfig,
    *,
    leg: str | None = None,
    number: int | None = None,
) -> DiarioPage:
    """Legge una pagina di giornata e restituisce classifica e partite."""
    soup = BeautifulSoup(html, "lxml")
    page_leg, page_number, page_date = _page_metadata(
        soup, leg=leg, number=number
    )
    standings, registry = _parse_standings(soup, config)
    matches = _parse_matches(soup, config, registry, page_date)
    absolute = absolute_round_number(
        page_leg, page_number, config.expected_teams
    )
    parsed = ParsedCompetition(
        config=config,
        standings=standings,
        rounds={absolute: Round(number=absolute, matches=matches)},
        source="diario",
    )
    return DiarioPage(
        leg=page_leg,
        leg_number=page_number,
        absolute_number=absolute,
        date=page_date,
        parsed=parsed,
    )


def previous_rounds(
    leg: str, number: int, expected_teams: int, count: int = 2
) -> list[tuple[str, int]]:
    """Le giornate immediatamente precedenti, anche a cavallo del ritorno."""
    total = expected_teams - 1
    current_leg, current_number = normalize_leg(leg), number
    result: list[tuple[str, int]] = []
    for _ in range(count):
        if current_number > 1:
            current_number -= 1
        elif current_leg == "Ritorno":
            current_leg = "Andata"
            current_number = total
        else:
            break
        result.append((current_leg, current_number))
    return result


def next_round(
    leg: str, number: int, expected_teams: int
) -> tuple[str, int] | None:
    """La giornata successiva, oppure None a fine stagione."""
    total = expected_teams - 1
    current_leg = normalize_leg(leg)
    if number < total:
        return current_leg, number + 1
    if current_leg == "Andata":
        return "Ritorno", 1
    return None


def load_diario_competition(
    session,
    config: CompetitionConfig,
    *,
    timeout: int = 30,
    previous_count: int = 2,
    fetch_page=None,
) -> ParsedCompetition:
    """Scarica la pagina base, le giornate precedenti e, se serve, la prossima.

    La pagina base di Diario mostra la giornata corrente o la prossima. Per
    l'ultimo risultato delle squadre sarde servono anche le giornate
    precedenti: con 18 squadre una squadra riposa una volta ogni 17 turni,
    quindi due giornate indietro sono sufficienti.
    """
    if fetch_page is None:

        def fetch_page(url: str, *, timeout: int = 30) -> str:
            return fetch_diario_page(session, url, timeout=timeout)

    base_url = diario_url(config)
    base = parse_diario_html(fetch_page(base_url, timeout=timeout), config)

    pages: list[DiarioPage] = [base]
    for prev_leg, prev_number in previous_rounds(
        base.leg, base.leg_number, config.expected_teams, previous_count
    ):
        url = diario_url(config, prev_leg, prev_number)
        try:
            pages.append(
                parse_diario_html(
                    fetch_page(url, timeout=timeout),
                    config,
                    leg=prev_leg,
                    number=prev_number,
                )
            )
        except (SourceError, ParseError) as exc:
            logger.warning("Diario: giornata precedente non disponibile: %s", exc)

    base_matches = base.parsed.rounds[base.absolute_number].matches
    if base_matches and all(match.status == "finished" for match in base_matches):
        following = next_round(
            base.leg, base.leg_number, config.expected_teams
        )
        if following is not None:
            next_leg, next_number = following
            url = diario_url(config, next_leg, next_number)
            try:
                pages.append(
                    parse_diario_html(
                        fetch_page(url, timeout=timeout),
                        config,
                        leg=next_leg,
                        number=next_number,
                    )
                )
            except (SourceError, ParseError) as exc:
                logger.warning("Diario: giornata successiva non disponibile: %s", exc)

    rounds: dict[int, Round] = {}
    for page in pages:
        for round_number, round_item in page.parsed.rounds.items():
            rounds.setdefault(round_number, round_item)

    return ParsedCompetition(
        config=config,
        standings=base.parsed.standings,
        rounds=rounds,
        source="diario",
    )
