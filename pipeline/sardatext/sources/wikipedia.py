"""Parser delle pagine di Wikipedia (Serie A, B, C/B e fallback D/G).

Le pagine usano tabelle ``wikitable`` per la classifica e tabelle di
calendario con date raggruppate da ``rowspan``. Il parser lavora su una
sezione (per i gironi) e ricostruisce le righe con :mod:`tables`.
"""

from __future__ import annotations

import logging
import re
from datetime import date

from bs4 import BeautifulSoup, Tag

from ..config import CompetitionConfig, SEASON_START_YEAR, WIKI_API
from ..dates import iso_kickoff, parse_italian_date, parse_time
from ..errors import ParseError, SourceError
from ..http import get_json
from ..model import Match, ParsedCompetition, Round, Standing
from ..registry import TeamRegistry, canonical_team_name
from ..tables import expand_table, table_text
from ..text import (
    clean_team_name,
    clean_text,
    normalize_key,
    parse_int,
    split_fixture,
)

logger = logging.getLogger(__name__)


def fetch_wikipedia_page(page: str, session, *, timeout: int = 30) -> str:
    """Scarica il wikitext HTML di una voce via API MediaWiki."""
    data = get_json(
        session,
        WIKI_API,
        params={
            "action": "parse",
            "page": page,
            "prop": "text",
            "format": "json",
            "formatversion": "2",
            "redirects": "1",
        },
        timeout=timeout,
    )
    if "error" in data:
        raise SourceError(f"Wikipedia: errore API per {page!r}: {data['error']}")
    try:
        return data["parse"]["text"]
    except (KeyError, TypeError) as exc:
        raise SourceError(f"Wikipedia: risposta inattesa per {page!r}") from exc


def parse_wikipedia_html(html: str, config: CompetitionConfig) -> ParsedCompetition:
    """Estrae classifica e calendario dalla pagina HTML di Wikipedia."""
    soup = BeautifulSoup(html, "lxml")
    region = _section_region(soup, config.wikipedia_section)
    standings, registry = _parse_standings(region, config)
    rounds = _parse_round_tables(region, config, registry, SEASON_START_YEAR)

    return ParsedCompetition(
        config=config,
        standings=standings,
        rounds=rounds,
        source="wikipedia",
    )


def _heading_level(node: Tag) -> int | None:
    """Livello di un heading, anche quando è avvolto da ``div.mw-heading``."""
    if node.name in ("h2", "h3", "h4"):
        return int(node.name[1])
    inner = node.find(["h2", "h3", "h4"], recursive=False)
    if inner is not None:
        return int(inner.name[1])
    return None


def _section_region(soup: BeautifulSoup, section: str | None) -> BeautifulSoup | Tag:
    """Limita il parsing a un girone (es. ``Girone B``) o all'intera pagina."""
    if not section:
        return soup

    target = normalize_key(section)
    heading = None
    for candidate in soup.find_all("h2"):
        heading_id = normalize_key(candidate.get("id", ""))
        if heading_id == target or normalize_key(candidate.get_text(" ", strip=True)) == target:
            heading = candidate
            break

    if heading is None:
        raise ParseError(f"Wikipedia: sezione {section!r} non trovata")

    # MediaWiki recente avvolge l'heading in un div.mw-heading: il contenuto
    # della sezione è fratello del wrapper, non dell'<h2>.
    wrapper = heading.parent
    if not (
        isinstance(wrapper, Tag)
        and wrapper.name == "div"
        and "mw-heading" in (wrapper.get("class") or [])
    ):
        wrapper = heading

    level = int(heading.name[1])
    nodes: list[str] = []
    for sibling in wrapper.next_siblings:
        if isinstance(sibling, Tag) and _heading_level(sibling) is not None:
            sibling_level = _heading_level(sibling)
            if sibling_level is not None and sibling_level <= level:
                break
        nodes.append(str(sibling))
    if not nodes:
        raise ParseError(f"Wikipedia: sezione {section!r} vuota")
    return BeautifulSoup("".join(nodes), "lxml")


def _find_standings_grid(
    region: BeautifulSoup | Tag, expected_teams: int
) -> tuple[list[list[str]], int, list[str], list[list[str]]]:
    """Trova la tabella di classifica giusta, ignorando tabelle di layout."""
    candidates: list[tuple[int, list[list[str]], int, list[str], list[list[str]]]] = []

    for table in region.find_all("table"):
        # Le tabelle di layout contengono una tabella vera: si scarta quella
        # esterna e si analizza quella interna.
        if table.find("table") is not None:
            continue

        grid = expand_table(table)
        for header_index, header_row in enumerate(grid):
            header = [normalize_key(cell) for cell in header_row]
            if "squadra" not in header:
                continue
            if not any(key in header for key in ("pt", "pti", "punti")):
                continue

            team_index = header.index("squadra")
            pos_index = header.index("pos") if "pos" in header else None
            if pos_index is None:
                continue

            data_rows: list[list[str]] = []
            for row in grid[header_index + 1 :]:
                if len(row) <= max(team_index, pos_index):
                    continue
                pos_text = clean_text(row[pos_index])
                team_text = clean_team_name(row[team_index])
                if re.fullmatch(r"\d+\.?", pos_text) and team_text:
                    data_rows.append(row)

            if len(data_rows) != expected_teams:
                continue

            score = sum(
                1
                for key in ("pt", "g", "v", "n", "p", "gf", "gs", "dr")
                if key in header
            )
            candidates.append((score, grid, header_index, header, data_rows))

    if not candidates:
        raise ParseError("Wikipedia: tabella di classifica non trovata")

    candidates.sort(key=lambda item: item[0], reverse=True)
    _, grid, header_index, header, data_rows = candidates[0]
    return grid, header_index, header, data_rows


def _header_index(header: list[str], *names: str) -> int:
    for name in names:
        if name in header:
            return header.index(name)
    raise ParseError(f"Wikipedia: colonna {names!r} non trovata in {header!r}")


def _parse_standings(
    region: BeautifulSoup | Tag, config: CompetitionConfig
) -> tuple[list[Standing], TeamRegistry]:
    grid, header_index, header, data_rows = _find_standings_grid(
        region, config.expected_teams
    )

    pos_idx = _header_index(header, "pos")
    team_idx = _header_index(header, "squadra")
    points_idx = _header_index(header, "pt", "pti", "punti")
    played_idx = _header_index(header, "g")
    won_idx = _header_index(header, "v")
    drawn_idx = _header_index(header, "n")
    lost_idx = _header_index(header, "p")
    gf_idx = _header_index(header, "gf")
    gs_idx = _header_index(header, "gs")

    raw: list[dict] = []
    for row in data_rows:
        team = canonical_team_name(row[team_idx])
        if not team:
            continue
        try:
            goals_for = parse_int(row[gf_idx])
            goals_against = parse_int(row[gs_idx])
            item = {
                "rank": parse_int(row[pos_idx]),
                "team": team,
                "played": parse_int(row[played_idx]),
                "won": parse_int(row[won_idx]),
                "drawn": parse_int(row[drawn_idx]),
                "lost": parse_int(row[lost_idx]),
                "goals_for": goals_for,
                "goals_against": goals_against,
                "goal_difference": goals_for - goals_against,
                "points": parse_int(row[points_idx]),
            }
        except ValueError as exc:
            raise ParseError(
                f"Wikipedia: riga di classifica non valida per {team!r}: {row!r}"
            ) from exc
        raw.append(item)

    if len(raw) != config.expected_teams:
        raise ParseError(
            f"Wikipedia: attese {config.expected_teams} squadre, trovate {len(raw)}"
        )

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


_ROUND_NUMBER_RE = re.compile(
    r"(?:(\d{1,2})ª\s+giornata|(?:andata|ritorno)\s*\((\d{1,2})ª\))",
    re.IGNORECASE,
)


def _round_numbers(table: Tag) -> list[int]:
    numbers: list[int] = []
    # "Nª giornata" da solo, oppure "andata (Nª)" / "ritorno (Nª)" negli
    # header delle tabelle a cinque colonne. Evita "Edizione 95ª" e
    # "1ª-13ª" delle tabelle allenatori.
    for match in _ROUND_NUMBER_RE.finditer(table_text(table)):
        value = match.group(1) or match.group(2)
        number = int(value)
        if number not in numbers:
            numbers.append(number)
    return numbers


def _parse_round_tables(
    region: BeautifulSoup | Tag,
    config: CompetitionConfig,
    registry: TeamRegistry,
    season_start_year: int,
) -> dict[int, Round]:
    best: dict[int, Round] = {}
    max_round = 2 * (config.expected_teams - 1)

    for table in region.find_all("table"):
        if table.find("table") is not None:
            continue

        numbers = [
            number
            for number in _round_numbers(table)
            if 1 <= number <= max_round
        ]
        if not numbers:
            continue

        grid = expand_table(table)
        if len(grid) < 3:
            continue

        max_columns = max(len(row) for row in grid)
        if max_columns >= 5:
            if len(numbers) < 2:
                logger.debug("Tabella a 5 colonne senza doppia giornata: %s", numbers)
                continue
            parsed_rounds = _parse_five_column_table(
                grid, numbers[0], numbers[1], config, registry, season_start_year
            )
        else:
            parsed_rounds = _parse_three_column_table(
                grid, numbers[0], config, registry, season_start_year
            )

        for parsed in parsed_rounds:
            # Una tabella di layout o una sezione statistiche può contenere
            # "Nª giornata" senza un calendario completo: scartala.
            if len(parsed.matches) < config.expected_matches - 1:
                continue
            current = best.get(parsed.number)
            if current is None or _round_score(parsed, config.expected_matches) > _round_score(
                current, config.expected_matches
            ):
                best[parsed.number] = parsed

    if not best:
        raise ParseError("Wikipedia: nessuna tabella di calendario trovata")
    return best


def _round_score(round_item: Round, expected_matches: int) -> tuple[int, int, int]:
    exact = 1 if len(round_item.matches) == expected_matches else 0
    finished = sum(1 for match in round_item.matches if match.status == "finished")
    return exact, finished, len(round_item.matches)


def _parse_three_column_table(
    grid: list[list[str]],
    number: int,
    config: CompetitionConfig,
    registry: TeamRegistry,
    season_start_year: int,
) -> list[Round]:
    matches: list[Match] = []
    carry_date: date | None = None

    for row in grid:
        if len(row) < 3:
            continue
        date_text, fixture_text, result_text = row[0], row[1], row[2]
        if not re.search(r"[-–—]", fixture_text):
            continue

        parsed_date = parse_italian_date(date_text, season_start_year)
        if parsed_date:
            carry_date = parsed_date
        match_date = parsed_date or carry_date
        if match_date is None:
            continue

        match = _build_match(
            fixture_text,
            result_text,
            match_date,
            config,
            registry,
            season_start_year,
        )
        if match:
            matches.append(match)

    return [Round(number=number, matches=tuple(matches))]


def _parse_five_column_table(
    grid: list[list[str]],
    andata_number: int,
    ritorno_number: int,
    config: CompetitionConfig,
    registry: TeamRegistry,
    season_start_year: int,
) -> list[Round]:
    andata_matches: list[Match] = []
    ritorno_matches: list[Match] = []
    carry_andata: date | None = None
    carry_ritorno: date | None = None

    for row in grid:
        if len(row) < 5:
            continue
        date_andata_text, result_andata, fixture_text, result_ritorno, date_ritorno_text = (
            row[0],
            row[1],
            row[2],
            row[3],
            row[4],
        )
        if not re.search(r"[-–—]", fixture_text):
            continue

        parsed_andata = parse_italian_date(date_andata_text, season_start_year)
        if parsed_andata:
            carry_andata = parsed_andata
        andata_date = parsed_andata or carry_andata

        parsed_ritorno = parse_italian_date(date_ritorno_text, season_start_year)
        if parsed_ritorno:
            carry_ritorno = parsed_ritorno
        ritorno_date = parsed_ritorno or carry_ritorno

        try:
            home_raw, away_raw = split_fixture(fixture_text, registry.known_keys)
        except ValueError:
            continue

        if andata_date is not None:
            match = _build_match_from_teams(
                home_raw,
                away_raw,
                result_andata,
                andata_date,
                config,
                registry,
                season_start_year,
            )
            if match:
                andata_matches.append(match)

        if ritorno_date is not None:
            match = _build_match_from_teams(
                away_raw,
                home_raw,
                result_ritorno,
                ritorno_date,
                config,
                registry,
                season_start_year,
            )
            if match:
                ritorno_matches.append(match)

    rounds: list[Round] = []
    if andata_matches:
        rounds.append(Round(number=andata_number, matches=tuple(andata_matches)))
    if ritorno_matches:
        rounds.append(Round(number=ritorno_number, matches=tuple(ritorno_matches)))
    return rounds


def _build_match(
    fixture_text: str,
    result_text: str,
    match_date: date,
    config: CompetitionConfig,
    registry: TeamRegistry,
    season_start_year: int,
) -> Match | None:
    try:
        home_raw, away_raw = split_fixture(fixture_text, registry.known_keys)
    except ValueError:
        return None
    return _build_match_from_teams(
        home_raw,
        away_raw,
        result_text,
        match_date,
        config,
        registry,
        season_start_year,
    )


def _build_match_from_teams(
    home_raw: str,
    away_raw: str,
    result_text: str,
    match_date: date,
    config: CompetitionConfig,
    registry: TeamRegistry,
    season_start_year: int,
) -> Match | None:
    try:
        home = registry.resolve(home_raw)
        away = registry.resolve(away_raw)
    except ValueError as exc:
        logger.warning("Wikipedia %s: partita ignorata (%s)", config.id, exc)
        return None

    if normalize_key(home) == normalize_key(away):
        logger.warning("Wikipedia %s: squadre uguali in %r", config.id, (home_raw, away_raw))
        return None

    result = clean_text(result_text)
    score = re.search(r"(\d{1,2})\s*[-–—]\s*(\d{1,2})", result)
    if score:
        home_goals = int(score.group(1))
        away_goals = int(score.group(2))
        status = "finished"
    else:
        home_goals = None
        away_goals = None
        status = (
            "postponed"
            if re.search(r"rinv|sosp|annull", result, re.IGNORECASE)
            else "scheduled"
        )

    at = parse_time(result)
    return Match(
        home=home,
        away=away,
        home_short=registry.short_name(home),
        away_short=registry.short_name(away),
        home_goals=home_goals,
        away_goals=away_goals,
        status=status,
        date=match_date.isoformat(),
        kickoff=iso_kickoff(match_date, at),
    )
