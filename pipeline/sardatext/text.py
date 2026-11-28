"""Normalizzazione di nomi, punteggi e stringhe teletext."""

from __future__ import annotations

import re
import unicodedata

_REF_RE = re.compile(r"\[\s*\d+\s*\]")
_PENALTY_RE = re.compile(r"\s*\(\s*[-−]?\d+\s*\)\s*$")
_WHITESPACE_RE = re.compile(r"\s+")
_ALLOWED_SHORT_RE = re.compile(r"^[A-Z0-9 .'\-]{1,12}$")

_GENERIC_WORDS = {
    "A",
    "AC",
    "ASD",
    "AS",
    "CALCIO",
    "CITTA",
    "CLUB",
    "FC",
    "POLISPORTIVA",
    "SOCIETA",
    "SPORTIVA",
    "SSD",
    "UNIONE",
    "1926",
    "1983",
}


def clean_text(value: str | None) -> str:
    """Ripulisce una cella HTML: nbsp, riferimenti e spazi multipli."""
    if value is None:
        return ""
    text = str(value).replace("\xa0", " ").replace("\u200b", "")
    text = _REF_RE.sub(" ", text)
    text = _WHITESPACE_RE.sub(" ", text)
    return text.strip()


def clean_team_name(value: str | None) -> str:
    """Nome squadra senza note, riferimenti o penalizzazioni tra parentesi."""
    text = clean_text(value)
    text = _PENALTY_RE.sub("", text).strip()
    text = text.strip(" ,;")
    return text


def strip_accents(value: str) -> str:
    """Rimuove gli accenti mantenendo le lettere base."""
    decomposed = unicodedata.normalize("NFKD", value)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def normalize_key(value: str | None) -> str:
    """Chiave di confronto per nomi di squadra e sezioni.

    Gli apostrofi, i punti e i trattini diventano spazi, quindi
    "C.O.S. Sarrabus-Ogliastra" e "COS Sarrabus Ogliastra" coincidono.
    """
    text = clean_text(value)
    text = text.replace("’", "'").replace("–", "-").replace("—", "-")
    text = strip_accents(text).lower()
    text = text.replace("c.o.s.", "cos")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return _WHITESPACE_RE.sub(" ", text).strip()


def ascii_upper(value: str) -> str:
    """Maiuscolo ASCII compatibile con la griglia Teletext."""
    text = strip_accents(value).upper()
    text = text.replace("’", "'").replace("–", "-").replace("—", "-")
    text = text.replace("&", " E ")
    text = re.sub(r"[^A-Z0-9 .'\-]+", " ", text)
    text = _WHITESPACE_RE.sub(" ", text)
    return text.strip()


def make_short_name(name: str, explicit: dict[str, str] | None = None) -> str:
    """Genera un nome breve di massimo 12 caratteri.

    La mappa esplicita ha sempre la precedenza; il fallback serve solo per
    squadre nuove o non ancora configurate.
    """
    if explicit:
        for key, short in explicit.items():
            if normalize_key(key) == normalize_key(name):
                return short

    short = ascii_upper(name)
    if len(short) <= 12:
        return short or "SQUADRA"

    words = [word for word in short.split() if word not in _GENERIC_WORDS]
    if not words:
        words = short.split()

    first = words[0]
    if len(first) <= 12:
        return first

    return (first[:11] + ".").strip()


def ensure_short_name(short: str) -> str:
    """Valida e, se serve, corregge un nome breve."""
    short = ascii_upper(short)[:12].strip()
    if not short:
        short = "SQUADRA"
    if not _ALLOWED_SHORT_RE.fullmatch(short):
        short = ascii_upper(short)[:12] or "SQUADRA"
    return short


def parse_int(value: str | None) -> int:
    """Estrae un intero da una cella, gestendo +, − e spazi."""
    text = clean_text(value).replace("−", "-").replace("–", "-")
    match = re.search(r"-?\d+", text)
    if not match:
        raise ValueError(f"numero non trovato in {value!r}")
    return int(match.group(0))


def split_fixture(fixture: str, known_keys: set[str]) -> tuple[str, str]:
    """Divide "Casa-Ospite" senza rompere nomi che contengono trattini.

    Prova tutte le posizioni del trattino e sceglie quella in cui entrambi
    i lati sono squadre note. Se nessuna combinazione è nota, usa l'ultimo
    trattino (le fonti usano il trattino anche nei nomi, ma raramente).
    """
    text = clean_text(fixture)
    positions = [match.start() for match in re.finditer(r"[-–—]", text)]
    if not positions:
        raise ValueError(f"partita senza trattino: {fixture!r}")

    for position in positions:
        left = clean_text(text[:position])
        right = clean_text(text[position + 1 :])
        if normalize_key(left) in known_keys and normalize_key(right) in known_keys:
            return left, right

    position = positions[-1]
    left = clean_text(text[:position])
    right = clean_text(text[position + 1 :])
    if not left or not right:
        raise ValueError(f"partita non valida: {fixture!r}")
    return left, right


def is_allowed_short_name(value: str) -> bool:
    return bool(_ALLOWED_SHORT_RE.fullmatch(value))
