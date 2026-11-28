"""Date, orari e fusi orari italiani."""

from __future__ import annotations

import re
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

ROME = ZoneInfo("Europe/Rome")

MONTHS: dict[str, int] = {
    "gen": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "mag": 5,
    "giu": 6,
    "lug": 7,
    "ago": 8,
    "set": 9,
    "ott": 10,
    "nov": 11,
    "dic": 12,
}

_MONTH_PATTERN = "|".join(MONTHS)
_ITALIAN_DATE_RE = re.compile(
    rf"(\d{{1,2}})\s*[º°]?\s*({_MONTH_PATTERN})\.?",
    re.IGNORECASE,
)
_TIME_RE = re.compile(r"\b([01]?\d|2[0-3]):([0-5]\d)\b")
_DMY_RE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")


def now_rome() -> datetime:
    return datetime.now(ROME)


def today_rome() -> date:
    return now_rome().date()


def season_year_for_month(month: int, season_start_year: int) -> int:
    """Agosto-dicembre appartengono all'anno iniziale, il resto al successivo."""
    return season_start_year if month >= 8 else season_start_year + 1


def parse_italian_date(text: str | None, season_start_year: int) -> date | None:
    """Legge "29 nov.", "1º nov." o "4 apr." e inferisce l'anno."""
    if not text:
        return None
    match = _ITALIAN_DATE_RE.search(text)
    if not match:
        return None
    day = int(match.group(1))
    month = MONTHS[match.group(2).lower()]
    year = season_year_for_month(month, season_start_year)
    try:
        return date(year, month, day)
    except ValueError:
        return None


def parse_time(text: str | None) -> time | None:
    """Legge un orario HH:MM da una cella."""
    if not text:
        return None
    match = _TIME_RE.search(text)
    if not match:
        return None
    return time(int(match.group(1)), int(match.group(2)))


def parse_dmy(text: str | None) -> date | None:
    """Legge una data DD/MM/YYYY (usata da Diario Sportivo)."""
    if not text:
        return None
    match = _DMY_RE.search(text)
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day)
    except ValueError:
        return None


def iso_date(value: date | None) -> str | None:
    return value.isoformat() if value else None


def iso_kickoff(value: date | None, at: time | None) -> str | None:
    """Datetime ISO con offset italiano, oppure None se l'ora è ignota."""
    if value is None or at is None:
        return None
    moment = datetime.combine(value, at, tzinfo=ROME)
    return moment.isoformat(timespec="seconds")


def iso_now(value: datetime | None = None) -> str:
    moment = value or now_rome()
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=ROME)
    return moment.astimezone(ROME).isoformat(timespec="seconds")


def parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=ROME)
    return moment.astimezone(ROME)
