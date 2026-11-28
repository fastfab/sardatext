#!/usr/bin/env python3
"""Costruisce ``public/snapshot.json`` per SARDATEXT.

Esempi:

    python -m pipeline.build_snapshot --fixtures --today 2026-11-27
    python -m pipeline.build_snapshot --output public/snapshot.json
    python -m pipeline.build_snapshot --previous public/snapshot.json \
        --output public/snapshot.json

In produzione il workflow scarica lo snapshot precedente, esegue la build e
pubblica il risultato su GitHub Pages. Se una fonte fallisce, la competizione
mantiene l'ultimo dato valido e viene marcata ``stale``.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
from collections import Counter
from dataclasses import replace
from datetime import date, datetime, time
from pathlib import Path

from .sardatext.config import (
    COMPETITIONS,
    COMPETITIONS_BY_ID,
    SARDINIAN_TEAMS,
    SCHEMA_VERSION,
    SEASON,
    CompetitionConfig,
)
from .sardatext.dates import ROME, iso_now, now_rome, parse_datetime
from .sardatext.errors import (
    ParseError,
    SardatextError,
    SourceError,
    ValidationError,
)
from .sardatext.http import make_session
from .sardatext.model import (
    Competition,
    Match,
    ParsedCompetition,
    Snapshot,
    Standing,
    competition_from_dict,
    find_last_match,
    find_next_match,
    last_match_payload,
    match_involves,
    next_match_payload,
)
from .sardatext.sources import diario, wikipedia
from .sardatext.text import is_allowed_short_name, normalize_key

logger = logging.getLogger("sardatext.build")

WIKIPEDIA_FIXTURES: dict[str, str] = {
    "serie-a": "serie-a-2026-27.json",
    "serie-b": "serie-b-2026-27.json",
    "serie-c-b": "serie-c-2026-27.json",
    "serie-d-g": "serie-d-2026-27.json",
}

ALLOWED_COMPETITION_STATUSES = {"ok", "stale", "error"}
ALLOWED_MATCH_STATUSES = {"finished", "scheduled", "postponed"}


# ---------------------------------------------------------------------------
# Caricamento fonti


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise SourceError(f"impossibile leggere {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise SourceError(f"JSON non valido in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise SourceError(f"{path}: atteso un oggetto JSON")
    return data


def _wikipedia_fixture_path(
    config: CompetitionConfig, fixtures_dir: Path
) -> Path:
    filename = WIKIPEDIA_FIXTURES.get(config.id)
    if filename is None:
        raise SourceError(f"nessuna fixture Wikipedia per {config.id}")
    return fixtures_dir / "wikipedia" / filename


def load_fixture_wikipedia(
    config: CompetitionConfig,
    fixtures_dir: Path,
    *,
    fallback: bool = False,
) -> ParsedCompetition:
    page_config = config
    if fallback:
        if not config.fallback_wikipedia_page or not config.fallback_wikipedia_section:
            raise SourceError(f"{config.id}: fallback Wikipedia non configurato")
        page_config = replace(
            config,
            wikipedia_page=config.fallback_wikipedia_page,
            wikipedia_section=config.fallback_wikipedia_section,
        )

    path = _wikipedia_fixture_path(config, fixtures_dir)
    data = _read_json(path)
    try:
        html = data["parse"]["text"]
    except (KeyError, TypeError) as exc:
        raise SourceError(f"{path}: risposta MediaWiki inattesa") from exc

    parsed = wikipedia.parse_wikipedia_html(html, page_config)
    if fallback:
        parsed.used_fallback = True
        parsed.source = "wikipedia-fallback"
        parsed.note = (
            "Fonte primaria Diario Sportivo non disponibile: "
            "usato il fallback Wikipedia."
        )
    return parsed


def _diario_fixture_files(fixtures_dir: Path, leg: str) -> dict[int, Path]:
    base = fixtures_dir / "diario"
    leg_pattern = f"serie-d-g-2026-27-{leg.lower()}-round-*.html"
    files = sorted(base.glob(leg_pattern))
    if not files:
        files = sorted(base.glob("serie-d-g-2026-27-round-*.html"))

    result: dict[int, Path] = {}
    for path in files:
        match = re.search(r"round-(\d+)\.html$", path.name)
        if match:
            result[int(match.group(1))] = path
    return result


def load_fixture_diario(
    config: CompetitionConfig,
    fixtures_dir: Path,
    *,
    leg: str = "Andata",
    base_round: int | None = None,
) -> ParsedCompetition:
    leg = diario.normalize_leg(leg)
    files = _diario_fixture_files(fixtures_dir, leg)
    if not files:
        raise SourceError(f"nessuna fixture Diario per {config.id}")

    if base_round is None:
        base_round = max(files)
    if base_round not in files:
        raise SourceError(f"fixture Diario mancante per la giornata {base_round}")

    def parse(number: int) -> diario.DiarioPage:
        html = files[number].read_text(encoding="utf-8")
        return diario.parse_diario_html(
            html, config, leg=leg, number=number
        )

    base = parse(base_round)
    pages: list[diario.DiarioPage] = [base]

    for prev_leg, prev_number in diario.previous_rounds(
        leg, base_round, config.expected_teams, count=2
    ):
        if prev_leg == leg and prev_number in files:
            pages.append(parse(prev_number))

    base_matches = base.parsed.rounds[base.absolute_number].matches
    if base_matches and all(
        match.status == "finished" for match in base_matches
    ):
        following = diario.next_round(leg, base_round, config.expected_teams)
        if following is not None:
            next_leg, next_number = following
            if next_leg == leg and next_number in files:
                pages.append(parse(next_number))

    rounds = {}
    for page in pages:
        for number, round_item in page.parsed.rounds.items():
            rounds.setdefault(number, round_item)

    return ParsedCompetition(
        config=config,
        standings=base.parsed.standings,
        rounds=rounds,
        source="diario",
    )


def load_live_wikipedia(
    config: CompetitionConfig, session, timeout: int
) -> ParsedCompetition:
    if not config.wikipedia_page:
        raise SourceError(f"{config.id}: pagina Wikipedia non configurata")
    html = wikipedia.fetch_wikipedia_page(
        config.wikipedia_page, session, timeout=timeout
    )
    return wikipedia.parse_wikipedia_html(html, config)


def load_live_diario(
    config: CompetitionConfig, session, timeout: int
) -> ParsedCompetition:
    return diario.load_diario_competition(session, config, timeout=timeout)


def load_live_wikipedia_fallback(
    config: CompetitionConfig, session, timeout: int
) -> ParsedCompetition:
    if not config.fallback_wikipedia_page or not config.fallback_wikipedia_section:
        raise SourceError(f"{config.id}: fallback Wikipedia non configurato")
    page_config = replace(
        config,
        wikipedia_page=config.fallback_wikipedia_page,
        wikipedia_section=config.fallback_wikipedia_section,
    )
    html = wikipedia.fetch_wikipedia_page(
        page_config.wikipedia_page, session, timeout=timeout
    )
    parsed = wikipedia.parse_wikipedia_html(html, page_config)
    parsed.used_fallback = True
    parsed.source = "wikipedia-fallback"
    parsed.note = (
        "Fonte primaria Diario Sportivo non disponibile: "
        "usato il fallback Wikipedia."
    )
    return parsed


def load_competition(
    config: CompetitionConfig, args: argparse.Namespace, session
) -> ParsedCompetition:
    if config.id == "serie-d-g":
        if args.dg_source == "wikipedia":
            if args.fixtures:
                return load_fixture_wikipedia(
                    config, args.fixtures_dir, fallback=True
                )
            return load_live_wikipedia_fallback(config, session, args.timeout)

        if args.dg_source == "diario":
            if args.fixtures:
                return load_fixture_diario(
                    config,
                    args.fixtures_dir,
                    leg=args.diario_leg,
                    base_round=args.diario_round,
                )
            return load_live_diario(config, session, args.timeout)

        # auto: Diario, poi Wikipedia.
        if args.fixtures:
            try:
                return load_fixture_diario(
                    config,
                    args.fixtures_dir,
                    leg=args.diario_leg,
                    base_round=args.diario_round,
                )
            except Exception as exc:
                logger.warning(
                    "Diario (fixture) non disponibile (%s): uso Wikipedia",
                    exc,
                )
                return load_fixture_wikipedia(
                    config, args.fixtures_dir, fallback=True
                )

        try:
            return load_live_diario(config, session, args.timeout)
        except Exception as exc:
            logger.warning(
                "Diario non disponibile (%s): provo il fallback Wikipedia", exc
            )
            try:
                return load_live_wikipedia_fallback(
                    config, session, args.timeout
                )
            except Exception as fallback_exc:
                raise SourceError(
                    "Serie D/G: né Diario Sportivo né Wikipedia sono "
                    f"disponibili ({exc}; {fallback_exc})"
                ) from fallback_exc

    if args.fixtures:
        return load_fixture_wikipedia(config, args.fixtures_dir)
    return load_live_wikipedia(config, session, args.timeout)


# ---------------------------------------------------------------------------
# Validazione


def _validate_standings(
    standings: list[Standing], config: CompetitionConfig
) -> list[str]:
    errors: list[str] = []
    if len(standings) != config.expected_teams:
        errors.append(
            f"attese {config.expected_teams} squadre, trovate {len(standings)}"
        )

    keys = [normalize_key(standing.team) for standing in standings]
    if len(set(keys)) != len(keys):
        errors.append("squadre duplicate in classifica")

    shorts = [standing.short_name for standing in standings]
    if len(set(shorts)) != len(shorts):
        errors.append("nomi brevi duplicati in classifica")

    previous_rank = 0
    for standing in standings:
        label = standing.team or "<senza nome>"
        if not standing.team:
            errors.append("squadra senza nome")
        if not (1 <= standing.rank <= config.expected_teams):
            errors.append(f"{label}: posizione fuori intervallo ({standing.rank})")
        if standing.rank < previous_rank:
            errors.append(f"{label}: classifica non ordinata per posizione")
        previous_rank = standing.rank

        if min(
            standing.played,
            standing.won,
            standing.drawn,
            standing.lost,
            standing.goals_for,
            standing.goals_against,
        ) < 0:
            errors.append(f"{label}: valori negativi in classifica")
        if standing.played != standing.won + standing.drawn + standing.lost:
            errors.append(f"{label}: G diverso da V+N+P")
        if standing.goal_difference != standing.goals_for - standing.goals_against:
            errors.append(f"{label}: differenza reti incoerente")
        if not is_allowed_short_name(standing.short_name):
            errors.append(
                f"{label}: nome breve non valido {standing.short_name!r}"
            )

    return errors


def _validate_match(
    match: Match, config: CompetitionConfig, team_keys: set[str]
) -> list[str]:
    errors: list[str] = []
    home_key = normalize_key(match.home)
    away_key = normalize_key(match.away)
    label = f"{match.home}-{match.away}"

    if home_key not in team_keys:
        errors.append(f"{label}: squadra di casa sconosciuta")
    if away_key not in team_keys:
        errors.append(f"{label}: squadra ospite sconosciuta")
    if home_key == away_key:
        errors.append(f"{label}: squadre uguali")
    if match.status not in ALLOWED_MATCH_STATUSES:
        errors.append(f"{label}: stato non valido {match.status!r}")

    if match.status == "finished":
        if match.home_goals is None or match.away_goals is None:
            errors.append(f"{label}: risultato mancante")
        elif match.home_goals < 0 or match.away_goals < 0:
            errors.append(f"{label}: gol negativi")
    elif match.home_goals is not None or match.away_goals is not None:
        errors.append(f"{label}: gol presenti in una partita non conclusa")

    if match.date:
        try:
            date.fromisoformat(match.date)
        except ValueError:
            errors.append(f"{label}: data non valida {match.date!r}")
    if match.kickoff:
        if "T" not in match.kickoff:
            errors.append(f"{label}: orario senza data {match.kickoff!r}")
        else:
            try:
                datetime.fromisoformat(match.kickoff)
            except ValueError:
                errors.append(f"{label}: orario non valido {match.kickoff!r}")

    if not is_allowed_short_name(match.home_short):
        errors.append(f"{label}: nome breve casa non valido")
    if not is_allowed_short_name(match.away_short):
        errors.append(f"{label}: nome breve ospite non valido")

    return errors


def _validate_round(
    round_item, config: CompetitionConfig, team_keys: set[str]
) -> list[str]:
    errors: list[str] = []
    max_round = 2 * (config.expected_teams - 1)
    if not (1 <= round_item.number <= max_round):
        errors.append(f"giornata fuori intervallo: {round_item.number}")
    if len(round_item.matches) != config.expected_matches:
        errors.append(
            f"giornata {round_item.number}: attese "
            f"{config.expected_matches} partite, trovate "
            f"{len(round_item.matches)}"
        )

    counts = Counter(
        [normalize_key(match.home) for match in round_item.matches]
        + [normalize_key(match.away) for match in round_item.matches]
    )
    if set(counts) != team_keys:
        errors.append(
            f"giornata {round_item.number}: squadre mancanti o inattese"
        )
    if any(count != 1 for count in counts.values()):
        errors.append(
            f"giornata {round_item.number}: una squadra compare più di una volta"
        )

    for match in round_item.matches:
        errors.extend(_validate_match(match, config, team_keys))
    return errors


def validate_parsed(parsed: ParsedCompetition) -> None:
    config = parsed.config
    errors = _validate_standings(parsed.standings, config)
    team_keys = {normalize_key(standing.team) for standing in parsed.standings}

    last, following = parsed.select_rounds()
    if last is None and following is None:
        errors.append("nessuna giornata con risultati o partite programmate")

    checked: set[int] = set()
    for round_item in (last, following):
        if round_item is None or round_item.number in checked:
            continue
        checked.add(round_item.number)
        errors.extend(_validate_round(round_item, config, team_keys))

    if last is not None and not any(
        match.status == "finished" for match in last.matches
    ):
        errors.append("ultima giornata senza partite concluse")
    if following is not None and not any(
        match.status in ("scheduled", "postponed") for match in following.matches
    ):
        errors.append("prossima giornata senza partite da giocare")

    if errors:
        raise ValidationError(f"{config.id}: " + "; ".join(errors))


def validate_competition(
    competition: Competition, config: CompetitionConfig
) -> None:
    errors = _validate_standings(competition.standings, config)
    team_keys = {
        normalize_key(standing.team) for standing in competition.standings
    }

    for round_item in (competition.last_round, competition.next_round):
        if round_item is not None:
            errors.extend(_validate_round(round_item, config, team_keys))

    if competition.id != config.id:
        errors.append(f"id competizione {competition.id!r} inatteso")
    if competition.name != config.name:
        errors.append(f"nome competizione {competition.name!r} inatteso")
    if competition.short_name != config.short_name:
        errors.append(
            f"nome breve competizione {competition.short_name!r} inatteso"
        )
    if competition.pages != config.pages:
        errors.append("mappa pagine incoerente")
    if competition.status not in ALLOWED_COMPETITION_STATUSES:
        errors.append(f"stato competizione non valido {competition.status!r}")
    if not competition.source:
        errors.append("fonte competizione mancante")
    if not competition.updated_at:
        errors.append("updatedAt mancante")
    else:
        try:
            datetime.fromisoformat(competition.updated_at)
        except ValueError:
            errors.append(f"updatedAt non valido {competition.updated_at!r}")

    if errors:
        raise ValidationError(f"{config.id}: " + "; ".join(errors))


def validate_snapshot(snapshot: Snapshot) -> None:
    errors: list[str] = []

    if snapshot.schema_version != SCHEMA_VERSION:
        errors.append(f"schemaVersion inatteso: {snapshot.schema_version}")
    if snapshot.season != SEASON:
        errors.append(f"stagione inattesa: {snapshot.season!r}")
    try:
        datetime.fromisoformat(snapshot.generated_at)
    except ValueError:
        errors.append(f"generatedAt non valido: {snapshot.generated_at!r}")

    expected_ids = [config.id for config in COMPETITIONS]
    actual_ids = [competition.id for competition in snapshot.competitions]
    if actual_ids != expected_ids:
        errors.append(
            f"competizioni {actual_ids!r} diverse da {expected_ids!r}"
        )

    for competition in snapshot.competitions:
        config = COMPETITIONS_BY_ID.get(competition.id)
        if config is None:
            errors.append(f"competizione sconosciuta: {competition.id!r}")
            continue
        try:
            validate_competition(competition, config)
        except ValidationError as exc:
            errors.append(str(exc))

    if not isinstance(snapshot.sardinia, dict):
        errors.append("payload sardinia non valido")
        sardinia_teams: list = []
    else:
        sardinia_teams = snapshot.sardinia.get("teams", [])
        if not isinstance(sardinia_teams, list):
            errors.append("sardinia.teams non è una lista")
            sardinia_teams = []

    for entry in sardinia_teams:
        if not isinstance(entry, dict):
            errors.append("voce sardinia non valida")
            continue
        competition_id = entry.get("competitionId")
        team = entry.get("team")
        if competition_id not in COMPETITIONS_BY_ID:
            errors.append(f"sardinia: competizione sconosciuta {competition_id!r}")
            continue
        competition = next(
            (
                item
                for item in snapshot.competitions
                if item.id == competition_id
            ),
            None,
        )
        if competition is None:
            errors.append(f"sardinia: competizione assente {competition_id!r}")
            continue
        standing = next(
            (
                item
                for item in competition.standings
                if normalize_key(item.team) == normalize_key(str(team or ""))
            ),
            None,
        )
        if standing is None:
            errors.append(f"sardinia: squadra {team!r} non in classifica")
            continue
        if entry.get("rank") != standing.rank:
            errors.append(f"sardinia: posizione incoerente per {team!r}")
        if entry.get("points") != standing.points:
            errors.append(f"sardinia: punti incoerenti per {team!r}")
        if entry.get("played") != standing.played:
            errors.append(f"sardinia: partite incoerenti per {team!r}")
        if entry.get("shortName") != standing.short_name:
            errors.append(f"sardinia: nome breve incoerente per {team!r}")
        if entry.get("lastMatch") is not None and not isinstance(
            entry["lastMatch"], dict
        ):
            errors.append(f"sardinia: lastMatch non valido per {team!r}")
        if entry.get("next") is not None and not isinstance(entry["next"], dict):
            errors.append(f"sardinia: next non valido per {team!r}")

    for competition_id, names in SARDINIAN_TEAMS.items():
        competition = next(
            (
                item
                for item in snapshot.competitions
                if item.id == competition_id
            ),
            None,
        )
        if competition is None:
            continue
        for name in names:
            standing = next(
                (
                    item
                    for item in competition.standings
                    if normalize_key(item.team) == normalize_key(name)
                ),
                None,
            )
            if standing is None:
                continue
            if not any(
                entry.get("competitionId") == competition_id
                and normalize_key(str(entry.get("team", "")))
                == normalize_key(name)
                for entry in sardinia_teams
                if isinstance(entry, dict)
            ):
                errors.append(f"sardinia: manca {name!r} ({competition_id})")

    if errors:
        raise ValidationError("snapshot non valido: " + "; ".join(errors))


# ---------------------------------------------------------------------------
# Costruzione


def resolve_now(args: argparse.Namespace) -> datetime:
    if args.now:
        moment = parse_datetime(args.now)
        if moment is None:
            raise ValidationError(f"--now non valido: {args.now!r}")
        return moment
    if args.today:
        try:
            day = date.fromisoformat(args.today)
        except ValueError as exc:
            raise ValidationError(
                f"--today non valido: {args.today!r}"
            ) from exc
        return datetime.combine(day, time(12, 0), tzinfo=ROME)
    return now_rome()


def competition_from_parsed(
    parsed: ParsedCompetition, now: datetime
) -> Competition:
    last, following = parsed.select_rounds()
    max_played = max(
        (standing.played for standing in parsed.standings), default=0
    )

    status = "ok"
    notes: list[str] = []
    if parsed.used_fallback and not parsed.note:
        status = "stale"
        notes.append(
            "Fonte primaria Diario Sportivo non disponibile: "
            "usato il fallback Wikipedia"
        )
    if last is not None and last.number > max_played + 1:
        status = "stale"
        notes.append(
            f"Classifica ferma alla {max_played}ª giornata, "
            f"risultati fino alla {last.number}ª"
        )
    if parsed.note:
        notes.append(parsed.note)

    note = ". ".join(dict.fromkeys(notes)) or None
    return Competition(
        id=parsed.config.id,
        name=parsed.config.name,
        short_name=parsed.config.short_name,
        pages=dict(parsed.config.pages),
        status=status,
        source=parsed.source,
        updated_at=iso_now(now),
        standings=list(parsed.standings),
        last_round=last,
        next_round=following,
        note=note,
    )


def previous_competition(previous: dict | None, competition_id: str) -> dict | None:
    if not previous:
        return None
    for item in previous.get("competitions", []):
        if isinstance(item, dict) and item.get("id") == competition_id:
            return item
    return None


def cached_from_previous(
    previous: dict | None,
    config: CompetitionConfig,
    reason: str,
    now: datetime,
) -> Competition | None:
    payload = previous_competition(previous, config.id)
    if payload is None:
        return None

    cached = competition_from_dict(payload)
    cached.id = config.id
    cached.name = config.name
    cached.short_name = config.short_name
    cached.pages = dict(config.pages)
    cached.status = "stale"
    cached.note = (
        f"Fonte non aggiornata ({reason}): "
        "dati dell'ultimo snapshot valido."
    )
    if not cached.updated_at and previous is not None:
        cached.updated_at = str(previous.get("generatedAt", iso_now(now)))
    return cached


def _payload_from_round(round_item, team: str, *, last: bool) -> dict | None:
    if round_item is None:
        return None
    key = normalize_key(team)
    for match in round_item.matches:
        if not match_involves(match, key):
            continue
        if last:
            if match.status != "finished":
                return None
            return last_match_payload(round_item, match, team)
        if match.status not in ("scheduled", "postponed"):
            return None
        return next_match_payload(round_item, match, team)
    return None


def build_sardinia(
    competitions: list[Competition],
    parsed_by_id: dict[str, ParsedCompetition],
    previous_sardinia: dict | None,
) -> dict:
    previous_by_key: dict[tuple[str, str], dict] = {}
    if isinstance(previous_sardinia, dict):
        for entry in previous_sardinia.get("teams", []):
            if isinstance(entry, dict):
                previous_by_key[
                    (
                        str(entry.get("competitionId", "")),
                        normalize_key(str(entry.get("team", ""))),
                    )
                ] = entry

    teams: list[dict] = []
    for competition in competitions:
        for team_name in SARDINIAN_TEAMS.get(competition.id, ()):
            standing = next(
                (
                    item
                    for item in competition.standings
                    if normalize_key(item.team) == normalize_key(team_name)
                ),
                None,
            )
            if standing is None:
                logger.warning(
                    "Squadra sarda %r non trovata in %s",
                    team_name,
                    competition.id,
                )
                continue

            parsed = parsed_by_id.get(competition.id)
            if parsed is not None:
                last = find_last_match(parsed.rounds, standing.team)
                following = find_next_match(parsed.rounds, standing.team)
                last_payload = (
                    last_match_payload(*last, standing.team) if last else None
                )
                next_payload = (
                    next_match_payload(*following, standing.team)
                    if following
                    else None
                )
            else:
                previous_entry = previous_by_key.get(
                    (competition.id, normalize_key(standing.team))
                )
                if previous_entry is not None:
                    last_payload = previous_entry.get("lastMatch")
                    next_payload = previous_entry.get("next")
                else:
                    last_payload = _payload_from_round(
                        competition.last_round, standing.team, last=True
                    )
                    next_payload = _payload_from_round(
                        competition.next_round, standing.team, last=False
                    )

            teams.append(
                {
                    "competitionId": competition.id,
                    "team": standing.team,
                    "shortName": standing.short_name,
                    "rank": standing.rank,
                    "points": standing.points,
                    "played": standing.played,
                    "lastMatch": last_payload,
                    "next": next_payload,
                }
            )

    return {"teams": teams}


def load_previous(path: Path | None) -> dict | None:
    if path is None:
        return None
    if not path.exists():
        logger.info("Snapshot precedente non trovato: %s", path)
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("Snapshot precedente illeggibile (%s): %s", path, exc)
        return None
    if not isinstance(data, dict):
        logger.warning("Snapshot precedente non è un oggetto JSON: %s", path)
        return None
    if data.get("schemaVersion") != SCHEMA_VERSION:
        logger.warning(
            "Snapshot precedente con schema %r: ignorato",
            data.get("schemaVersion"),
        )
        return None
    if data.get("season") != SEASON:
        logger.warning(
            "Snapshot precedente di stagione %r: ignorato",
            data.get("season"),
        )
        return None
    return data


def _short_reason(exc: Exception) -> str:
    if isinstance(exc, SourceError):
        return "fonte non raggiungibile"
    if isinstance(exc, ParseError):
        return "formato della fonte cambiato"
    if isinstance(exc, ValidationError):
        return "dati non validi"
    lines = str(exc).strip().splitlines()
    reason = lines[0] if lines else type(exc).__name__
    return reason[:80]


def write_snapshot(snapshot: Snapshot, output: Path) -> dict:
    payload = snapshot.to_dict()
    output.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    temporary = output.with_name(output.name + ".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(output)
    return payload


def print_summary(snapshot: Snapshot) -> None:
    print(f"SARDATEXT {snapshot.season} - {snapshot.generated_at}")
    for competition in snapshot.competitions:
        last = competition.last_round.number if competition.last_round else "-"
        following = competition.next_round.number if competition.next_round else "-"
        print(
            f"  {competition.name:<20} {competition.status:<5} "
            f"{len(competition.standings):>2} squadre  "
            f"ultima {last:>2}  prossima {following:>2}  "
            f"[{competition.source}]"
        )
        if competition.note:
            print(f"    nota: {competition.note}")
    print(
        "  Sardegna: "
        f"{len(snapshot.sardinia.get('teams', []))} squadre"
    )


def build_snapshot(args: argparse.Namespace) -> dict:
    now = resolve_now(args)
    previous = load_previous(args.previous)
    previous_sardinia = previous.get("sardinia", {}) if previous else {}
    session = None if args.fixtures else make_session()

    competitions: list[Competition] = []
    parsed_by_id: dict[str, ParsedCompetition] = {}

    for config in COMPETITIONS:
        try:
            parsed = load_competition(config, args, session)
            validate_parsed(parsed)
            competition = competition_from_parsed(parsed, now)
            validate_competition(competition, config)
            competitions.append(competition)
            parsed_by_id[config.id] = parsed
            last = competition.last_round.number if competition.last_round else "-"
            following = (
                competition.next_round.number if competition.next_round else "-"
            )
            logger.info(
                "%s: %d squadre, ultima %s, prossima %s",
                config.id,
                len(competition.standings),
                last,
                following,
            )
        except Exception as exc:
            logger.exception("%s: aggiornamento fallito", config.id)
            cached = cached_from_previous(
                previous, config, _short_reason(exc), now
            )
            if cached is None:
                raise
            validate_competition(cached, config)
            competitions.append(cached)
            logger.warning(
                "%s: uso lo snapshot precedente (%s)",
                config.id,
                cached.updated_at,
            )

    sardinia = build_sardinia(competitions, parsed_by_id, previous_sardinia)
    snapshot = Snapshot(
        schema_version=SCHEMA_VERSION,
        generated_at=iso_now(now),
        season=SEASON,
        stale=any(
            competition.status != "ok" for competition in competitions
        ),
        competitions=competitions,
        sardinia=sardinia,
    )
    validate_snapshot(snapshot)
    payload = write_snapshot(snapshot, args.output)
    print_summary(snapshot)
    return payload


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Costruisce lo snapshot dati di SARDATEXT."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("public/snapshot.json"),
        help="file di output (default: public/snapshot.json)",
    )
    parser.add_argument(
        "--previous",
        type=Path,
        default=None,
        help="snapshot precedente da usare come cache",
    )
    parser.add_argument(
        "--fixtures",
        action="store_true",
        help="usa le fixture locali invece della rete",
    )
    parser.add_argument(
        "--fixtures-dir",
        type=Path,
        default=Path("fixtures"),
        help="directory delle fixture (default: fixtures)",
    )
    parser.add_argument(
        "--diario-round",
        type=int,
        default=None,
        help="giornata Diario da usare come base in modalità fixture",
    )
    parser.add_argument(
        "--diario-leg",
        type=str.capitalize,
        choices=["Andata", "Ritorno"],
        default="Andata",
        help="andata o ritorno per le fixture Diario",
    )
    parser.add_argument(
        "--dg-source",
        choices=["auto", "diario", "wikipedia"],
        default="auto",
        help="fonte per la Serie D/G (default: auto)",
    )
    moment = parser.add_mutually_exclusive_group()
    moment.add_argument(
        "--today",
        default=None,
        help="data ISO per un generatedAt deterministico",
    )
    moment.add_argument(
        "--now",
        default=None,
        help="datetime ISO per un generatedAt deterministico",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="timeout HTTP in secondi (default: 30)",
    )
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(levelname)s %(name)s: %(message)s",
    )
    try:
        build_snapshot(args)
    except SardatextError as exc:
        logger.error("Snapshot non prodotto: %s", exc)
        return 1
    except Exception:
        logger.exception("Errore imprevisto")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
