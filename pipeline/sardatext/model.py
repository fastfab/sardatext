"""Modello dati dello snapshot e selezione delle giornate."""

from __future__ import annotations

from dataclasses import dataclass, field

from .config import CompetitionConfig
from .text import normalize_key


@dataclass(frozen=True)
class Standing:
    rank: int
    team: str
    short_name: str
    played: int
    won: int
    drawn: int
    lost: int
    goals_for: int
    goals_against: int
    goal_difference: int
    points: int
    sardinian: bool = False

    def to_dict(self) -> dict:
        return {
            "rank": self.rank,
            "team": self.team,
            "shortName": self.short_name,
            "played": self.played,
            "won": self.won,
            "drawn": self.drawn,
            "lost": self.lost,
            "goalsFor": self.goals_for,
            "goalsAgainst": self.goals_against,
            "goalDifference": self.goal_difference,
            "points": self.points,
            "sardinian": self.sardinian,
        }


@dataclass(frozen=True)
class Match:
    home: str
    away: str
    home_short: str
    away_short: str
    home_goals: int | None
    away_goals: int | None
    status: str
    date: str | None = None
    kickoff: str | None = None

    def to_dict(self) -> dict:
        return {
            "home": self.home,
            "away": self.away,
            "homeShort": self.home_short,
            "awayShort": self.away_short,
            "homeGoals": self.home_goals,
            "awayGoals": self.away_goals,
            "status": self.status,
            "date": self.date,
            "kickoff": self.kickoff,
        }


@dataclass(frozen=True)
class Round:
    number: int
    matches: tuple[Match, ...]

    def to_dict(self) -> dict:
        return {
            "number": self.number,
            "matches": [match.to_dict() for match in self.matches],
        }


@dataclass
class ParsedCompetition:
    config: CompetitionConfig
    standings: list[Standing]
    rounds: dict[int, Round]
    source: str
    used_fallback: bool = False
    note: str | None = None

    @property
    def max_played(self) -> int:
        return max((standing.played for standing in self.standings), default=0)

    @property
    def standings_by_key(self) -> dict[str, Standing]:
        return {normalize_key(standing.team): standing for standing in self.standings}

    def select_rounds(self) -> tuple[Round | None, Round | None]:
        """Sceglie l'ultima giornata con un risultato e la prossima da giocare.

        Durante un turno spezzato la stessa giornata può essere sia l'ultima
        (per le partite già giocate) sia la prossima (per quelle ancora da
        giocare). È il comportamento desiderato: la 202 mostra i risultati
        parziali, la 204 le partite che mancano.
        """
        rounds = sorted(self.rounds.values(), key=lambda item: item.number)

        last: Round | None = None
        for item in rounds:
            if any(match.status == "finished" for match in item.matches):
                last = item

        if last is None:
            candidates = [
                item
                for item in rounds
                if any(match.status in ("scheduled", "postponed") for match in item.matches)
            ]
        else:
            candidates = [
                item
                for item in rounds
                if item.number >= last.number
                and any(
                    match.status in ("scheduled", "postponed")
                    for match in item.matches
                )
            ]

        next_round = min(candidates, key=lambda item: item.number) if candidates else None
        return last, next_round


@dataclass
class Competition:
    id: str
    name: str
    short_name: str
    pages: dict[str, int]
    status: str
    source: str
    updated_at: str
    standings: list[Standing]
    last_round: Round | None
    next_round: Round | None
    note: str | None = None

    def to_dict(self) -> dict:
        payload = {
            "id": self.id,
            "name": self.name,
            "shortName": self.short_name,
            "pages": self.pages,
            "status": self.status,
            "source": self.source,
            "updatedAt": self.updated_at,
            "standings": [standing.to_dict() for standing in self.standings],
            "lastRound": self.last_round.to_dict() if self.last_round else None,
            "nextRound": self.next_round.to_dict() if self.next_round else None,
        }
        if self.note:
            payload["note"] = self.note
        return payload


@dataclass
class Snapshot:
    schema_version: int
    generated_at: str
    season: str
    stale: bool
    competitions: list[Competition]
    sardinia: dict
    extra: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        payload = {
            "schemaVersion": self.schema_version,
            "generatedAt": self.generated_at,
            "season": self.season,
            "stale": self.stale,
            "competitions": [competition.to_dict() for competition in self.competitions],
            "sardinia": self.sardinia,
        }
        payload.update(self.extra)
        return payload


def match_involves(match: Match, team_key: str) -> bool:
    return (
        normalize_key(match.home) == team_key
        or normalize_key(match.away) == team_key
    )


def find_last_match(
    rounds: dict[int, Round], team: str
) -> tuple[Round, Match] | None:
    """Ultima partita conclusa della squadra, anche in una giornata precedente."""
    key = normalize_key(team)
    candidates: list[tuple[str, int, str, Round, Match]] = []
    for round_item in rounds.values():
        for match in round_item.matches:
            if match.status != "finished" or not match_involves(match, key):
                continue
            candidates.append(
                (
                    match.date or "0000-01-01",
                    round_item.number,
                    match.kickoff or "",
                    round_item,
                    match,
                )
            )
    if not candidates:
        return None
    candidates.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
    _, _, _, round_item, match = candidates[0]
    return round_item, match


def find_next_match(
    rounds: dict[int, Round],
    team: str,
    *,
    after_round: int | None = None,
) -> tuple[Round, Match] | None:
    """Prossima partita non ancora giocata (recuperi inclusi)."""
    key = normalize_key(team)
    candidates: list[tuple[str, int, str, Round, Match]] = []
    for round_item in rounds.values():
        if after_round is not None and round_item.number < after_round:
            continue
        for match in round_item.matches:
            if match.status not in ("scheduled", "postponed"):
                continue
            if not match_involves(match, key):
                continue
            candidates.append(
                (
                    match.date or "9999-12-31",
                    round_item.number,
                    match.kickoff or "",
                    round_item,
                    match,
                )
            )
    if not candidates:
        return None
    candidates.sort(key=lambda item: (item[0], item[1], item[2]))
    _, _, _, round_item, match = candidates[0]
    return round_item, match


def last_match_payload(round_item: Round, match: Match, team: str) -> dict | None:
    key = normalize_key(team)
    if normalize_key(match.home) == key:
        venue = "home"
        opponent = match.away
        opponent_short = match.away_short
        goals_for = match.home_goals
        goals_against = match.away_goals
    else:
        venue = "away"
        opponent = match.home
        opponent_short = match.home_short
        goals_for = match.away_goals
        goals_against = match.home_goals

    if goals_for is None or goals_against is None:
        return None

    outcome = "V" if goals_for > goals_against else "N" if goals_for == goals_against else "P"
    score = f"{match.home_goals}-{match.away_goals}"
    text = f"{match.home_short}-{match.away_short} {score}"

    return {
        "round": round_item.number,
        "home": match.home,
        "away": match.away,
        "homeShort": match.home_short,
        "awayShort": match.away_short,
        "homeGoals": match.home_goals,
        "awayGoals": match.away_goals,
        "venue": venue,
        "opponent": opponent,
        "opponentShort": opponent_short,
        "score": score,
        "outcome": outcome,
        "text": text,
        "date": match.date,
        "kickoff": match.kickoff,
    }


def next_match_payload(round_item: Round, match: Match, team: str) -> dict:
    key = normalize_key(team)
    if normalize_key(match.home) == key:
        venue = "home"
        opponent = match.away
        opponent_short = match.away_short
        team_short = match.home_short
    else:
        venue = "away"
        opponent = match.home
        opponent_short = match.home_short
        team_short = match.away_short

    return {
        "round": round_item.number,
        "team": team,
        "teamShort": team_short,
        "opponent": opponent,
        "opponentShort": opponent_short,
        "venue": venue,
        "text": f"{match.home_short}-{match.away_short}",
        "date": match.date,
        "kickoff": match.kickoff,
    }


def standing_from_dict(payload: dict) -> Standing:
    return Standing(
        rank=int(payload["rank"]),
        team=str(payload["team"]),
        short_name=str(payload["shortName"]),
        played=int(payload["played"]),
        won=int(payload["won"]),
        drawn=int(payload["drawn"]),
        lost=int(payload["lost"]),
        goals_for=int(payload["goalsFor"]),
        goals_against=int(payload["goalsAgainst"]),
        goal_difference=int(payload["goalDifference"]),
        points=int(payload["points"]),
        sardinian=bool(payload.get("sardinian", False)),
    )


def match_from_dict(payload: dict) -> Match:
    return Match(
        home=str(payload["home"]),
        away=str(payload["away"]),
        home_short=str(payload["homeShort"]),
        away_short=str(payload["awayShort"]),
        home_goals=payload.get("homeGoals"),
        away_goals=payload.get("awayGoals"),
        status=str(payload["status"]),
        date=payload.get("date"),
        kickoff=payload.get("kickoff"),
    )


def round_from_dict(payload: dict) -> Round:
    return Round(
        number=int(payload["number"]),
        matches=tuple(match_from_dict(match) for match in payload.get("matches", [])),
    )


def competition_from_dict(payload: dict) -> Competition:
    """Ricostruisce una competizione da uno snapshot precedente."""
    return Competition(
        id=str(payload["id"]),
        name=str(payload["name"]),
        short_name=str(payload["shortName"]),
        pages={str(key): int(value) for key, value in payload.get("pages", {}).items()},
        status=str(payload.get("status", "stale")),
        source=str(payload.get("source", "cache")),
        updated_at=str(payload.get("updatedAt", "")),
        standings=[
            standing_from_dict(item) for item in payload.get("standings", [])
        ],
        last_round=(
            round_from_dict(payload["lastRound"])
            if payload.get("lastRound")
            else None
        ),
        next_round=(
            round_from_dict(payload["nextRound"])
            if payload.get("nextRound")
            else None
        ),
        note=payload.get("note"),
    )
