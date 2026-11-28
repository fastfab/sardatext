"""Configurazione statica della pipeline.

Qui vivono solo cose che cambiano una volta per stagione: competizioni,
pagine, fonti, nomi brevi e l'elenco delle squadre sarde. I parser non
contengono nomi di squadre o URL hardcoded.
"""

from __future__ import annotations

from dataclasses import dataclass, field

SEASON = "2026/27"
SEASON_START_YEAR = 2026
SCHEMA_VERSION = 1

WIKI_API = "https://it.wikipedia.org/w/api.php"
WIKI_USER_AGENT = (
    "SARDATEXT/0.1 (https://github.com/fastfab/sardatext; "
    "progetto personale di risultati calcistici)"
)

DIARIO_ORIGIN = "https://sardegna.diariosportivo.it"
DIARIO_SEASON_PATH = "2026-2027"
DIARIO_COMPETITION_PATH = "Serie D/G"
DIARIO_BASE_URL = (
    f"{DIARIO_ORIGIN}/classifiche-e-risultati/"
    f"{DIARIO_SEASON_PATH}/{DIARIO_COMPETITION_PATH}"
)


@dataclass(frozen=True)
class CompetitionConfig:
    """Descrizione di una competizione seguita dall'app."""

    id: str
    name: str
    short_name: str
    source: str
    expected_teams: int
    expected_matches: int
    pages: dict[str, int] = field(default_factory=dict)
    wikipedia_page: str | None = None
    wikipedia_section: str | None = None
    diario_path: str | None = None
    fallback_wikipedia_page: str | None = None
    fallback_wikipedia_section: str | None = None


COMPETITIONS: tuple[CompetitionConfig, ...] = (
    CompetitionConfig(
        id="serie-a",
        name="SERIE A",
        short_name="SERIE A",
        source="wikipedia",
        expected_teams=20,
        expected_matches=10,
        pages={"results": 202, "standings": 203, "fixtures": 204},
        wikipedia_page="Serie A 2026-2027",
    ),
    CompetitionConfig(
        id="serie-b",
        name="SERIE B",
        short_name="SERIE B",
        source="wikipedia",
        expected_teams=20,
        expected_matches=10,
        pages={"results": 209, "standings": 210, "fixtures": 211},
        wikipedia_page="Serie B 2026-2027",
    ),
    CompetitionConfig(
        id="serie-c-b",
        name="SERIE C GIRONE B",
        short_name="SERIE C/B",
        source="wikipedia",
        expected_teams=20,
        expected_matches=10,
        pages={"results": 215, "standings": 215},
        wikipedia_page="Serie C 2026-2027",
        wikipedia_section="Girone B",
    ),
    CompetitionConfig(
        id="serie-d-g",
        name="SERIE D GIRONE G",
        short_name="SERIE D/G",
        source="diario",
        expected_teams=18,
        expected_matches=9,
        pages={"results": 257, "standings": 257},
        diario_path=DIARIO_COMPETITION_PATH,
        fallback_wikipedia_page="Serie D 2026-2027 (gironi G-H-I)",
        fallback_wikipedia_section="Girone G",
    ),
)

COMPETITIONS_BY_ID: dict[str, CompetitionConfig] = {
    competition.id: competition for competition in COMPETITIONS
}


# Squadre sarde, nell'ordine in cui compaiono nella pagina 250.
# I nomi sono quelli canonici usati nello snapshot.
SARDINIAN_TEAMS: dict[str, tuple[str, ...]] = {
    "serie-a": ("Cagliari",),
    "serie-c-b": ("Torres",),
    "serie-d-g": (
        "Budoni",
        "COS Sarrabus Ogliastra",
        "Latte Dolce",
        "Monastir",
        "Ossese",
    ),
}


# Nomi brevi per la griglia 40x25. La chiave è il nome canonico.
# Se una squadra non è elencata, la pipeline genera un'abbreviazione
# ragionevole e la pagina continua a funzionare.
TEAM_SHORT_NAMES: dict[str, str] = {
    # Serie A
    "Lazio": "LAZIO",
    "Roma": "ROMA",
    "Inter": "INTER",
    "Milan": "MILAN",
    "Como": "COMO",
    "Juventus": "JUVENTUS",
    "Frosinone": "FROSINONE",
    "Napoli": "NAPOLI",
    "Bologna": "BOLOGNA",
    "Genoa": "GENOA",
    "Cagliari": "CAGLIARI",
    "Atalanta": "ATALANTA",
    "Torino": "TORINO",
    "Monza": "MONZA",
    "Lecce": "LECCE",
    "Fiorentina": "FIORENTINA",
    "Parma": "PARMA",
    "Sassuolo": "SASSUOLO",
    "Udinese": "UDINESE",
    "Venezia": "VENEZIA",
    # Serie B
    "Palermo": "PALERMO",
    "Modena": "MODENA",
    "Avellino": "AVELLINO",
    "Mantova": "MANTOVA",
    "Ascoli": "ASCOLI",
    "Cesena": "CESENA",
    "Pisa": "PISA",
    "Benevento": "BENEVENTO",
    "Südtirol": "SUDTIROL",
    "Sampdoria": "SAMPDORIA",
    "Verona": "VERONA",
    "Padova": "PADOVA",
    "Carrarese": "CARRARESE",
    "Cremonese": "CREMONESE",
    "Virtus Entella": "ENTELLA",
    "Juve Stabia": "JUVE STABIA",
    "Catanzaro": "CATANZARO",
    "Arezzo": "AREZZO",
    "Vicenza": "VICENZA",
    "Empoli": "EMPOLI",
    # Serie C Girone B
    "Spezia": "SPEZIA",
    "Ravenna": "RAVENNA",
    "Pescara": "PESCARA",
    "Torres": "TORRES",
    "Guidonia Montecelio": "GUIDONIA",
    "Grosseto": "GROSSETO",
    "Reggiana": "REGGIANA",
    "Latina": "LATINA",
    "Livorno": "LIVORNO",
    "Perugia": "PERUGIA",
    "Atalanta U23": "ATALANTA U23",
    "Campobasso": "CAMPOBASSO",
    "Pineto": "PINETO",
    "Pianese": "PIANESE",
    "Forlì": "FORLI",
    "Vado": "VADO",
    "Ostiamare": "OSTIAMARE",
    "Gubbio": "GUBBIO",
    "Sambenedettese": "SAMBENED.",
    "Vis Pesaro": "VIS PESARO",
    # Serie D Girone G
    "Sarnese": "SARNESE",
    "Trastevere": "TRASTEVERE",
    "Monastir": "MONASTIR",
    "Albalonga": "ALBALONGA",
    "Vigor Campagnano": "VIGOR CAMP.",
    "UniPomezia": "UNIPOMEZIA",
    "Anzio": "ANZIO",
    "Aranova": "ARANOVA",
    "Afragolese": "AFRAGOLESE",
    "Paganese": "PAGANESE",
    "Ossese": "OSSESE",
    "Anagni": "ANAGNI",
    "Budoni": "BUDONI",
    "Venafro": "VENAFRO",
    "COS Sarrabus Ogliastra": "COS",
    "Gelbison": "GELBISON",
    "Latte Dolce": "LATTE D.",
    "Atletico Lodigiani": "ATL. LODIG.",
}


# Alias osservati nelle fonti. La chiave è il nome così come appare,
# il valore è il nome canonico dello snapshot.
TEAM_ALIASES: dict[str, str] = {
    # Diario Sportivo usa nomi più lunghi di Wikipedia.
    "Sarnese 1926": "Sarnese",
    "Trastevere Calcio": "Trastevere",
    "Monastir 1983": "Monastir",
    "Vigor Campagnano Gialloblù": "Vigor Campagnano",
    "Vigor Campagnano Gialloblu": "Vigor Campagnano",
    "Unipomezia": "UniPomezia",
    "Polisportiva Ossese": "Ossese",
    "Paganese 1926": "Paganese",
    "Città di Anagni": "Anagni",
    "Citta di Anagni": "Anagni",
    "Anzio Calcio 1924": "Anzio",
    "C.O.S. Sarrabus-Ogliastra": "COS Sarrabus Ogliastra",
    "COS Sarrabus-Ogliastra": "COS Sarrabus Ogliastra",
    "COS Sarrabus Ogliastra": "COS Sarrabus Ogliastra",
    "Latte Dolce Calcio": "Latte Dolce",
    # Varianti accentate o con punto.
    "Südtirol": "Südtirol",
    "Sudtirol": "Südtirol",
    "Forlì": "Forlì",
    "Forli": "Forlì",
}
