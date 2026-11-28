# Pipeline dati

La pipeline Python scarica le fonti, estrae classifiche, risultati e prossimo
turno, valida i conteggi e produce `public/snapshot.json`, il feed statico usato
dall'app.

Stato: implementata e coperta da test con fixture congelate.

## Struttura

```text
pipeline/
├── build_snapshot.py          CLI e orchestrazione
├── requirements.txt           dipendenze runtime
├── requirements-dev.txt       dipendenze runtime + pytest
├── sardatext/
│   ├── config.py              competizioni, pagine, squadre sarde, nomi brevi
│   ├── dates.py               date italiane, orari, Europe/Rome
│   ├── errors.py              errori condivisi
│   ├── http.py                sessioni HTTP con retry
│   ├── model.py               dataclass e selezione giornate
│   ├── registry.py            alias e risoluzione squadre
│   ├── tables.py              espansione rowspan/colspan
│   ├── text.py                normalizzazione nomi e stringhe
│   └── sources/
│       ├── diario.py          Diario Sportivo (Serie D/G)
│       └── wikipedia.py       Wikipedia (A, B, C/B, fallback D/G)
└── tests/                     pytest
```

## Installazione

```bash
python3 -m venv .venv
.venv/bin/pip install -r pipeline/requirements-dev.txt
```

## Test

```bash
.venv/bin/python -m pytest pipeline/tests -q
```

I test usano esclusivamente le fixture in `../fixtures/`: nessuna rete.

## Build

Snapshot di prova dalle fixture:

```bash
.venv/bin/python -m pipeline.build_snapshot \
  --fixtures --today 2026-11-27 \
  --output /tmp/snapshot.json
```

Snapshot live:

```bash
.venv/bin/python -m pipeline.build_snapshot \
  --output public/snapshot.json
```

Con cache dello snapshot precedente:

```bash
.venv/bin/python -m pipeline.build_snapshot \
  --previous public/snapshot.json \
  --output public/snapshot.json
```

### Opzioni principali

| Opzione | Note |
|---|---|
| `--output` | Default `public/snapshot.json`. |
| `--previous` | Snapshot da usare come cache se una fonte fallisce. |
| `--fixtures` | Usa le fixture locali invece della rete. |
| `--fixtures-dir` | Default `fixtures`. |
| `--diario-round` | Giornata Diario di base in modalità fixture. |
| `--diario-leg` | `Andata` o `Ritorno` per le fixture Diario. |
| `--dg-source` | `auto`, `diario` o `wikipedia` per la Serie D/G. |
| `--today` / `--now` | `generatedAt` deterministico per i test. |
| `--timeout` | Timeout HTTP in secondi. |
| `--log-level` | `DEBUG`, `INFO`, `WARNING`, `ERROR`. |

## Comportamento

- Serie A, B e C/B: Wikipedia.
- Serie D/G: Diario Sportivo; se non disponibile, fallback Wikipedia.
- La D/G con fallback Wikipedia viene marcata `stale`, perché la classifica può
  essere più vecchia dei risultati.
- Se una fonte fallisce e esiste uno snapshot precedente, la competizione viene
  mantenuta e marcata `stale`; `updatedAt` resta quello dell'ultimo dato valido.
- Se non esiste né la fonte né una cache valida, la build fallisce: non viene
  pubblicato uno snapshot parziale.
- La scrittura di `snapshot.json` è atomica.
- La validazione controlla numero di squadre, numero di partite, duplicati,
  coerenza `G = V + N + P`, differenza reti, date, orari e payload sardo.

## Fixture

Le fixture sono state congelate il 27/11/2026:

- `fixtures/wikipedia/serie-{a,b,c,d}-2026-27.json` — risposte API MediaWiki;
- `fixtures/diario/serie-d-g-2026-27-round-{13,14}.html` — pagine Diario.

Servono a riprodurre:

- classifica con pari merito (Serie C/B, Pescara e Torres al 3° posto);
- penalizzazione in classifica (Serie B, Juve Stabia);
- giornata in corso con risultati parziali (Serie A, 13ª);
- fallback Wikipedia per la D/G con classifica ferma all'11ª e calendario alla
  13ª;
- giornata di Diario non ancora giocata (14ª) e giornata conclusa (13ª).

## Workflow

`.github/workflows/update-data.yml`:

1. esegue i test;
2. scarica lo snapshot precedente da GitHub Pages;
3. esegue la build live;
4. pubblica `public/` su GitHub Pages.

Il cron è `*/15 * * * *`. Non ci sono segreti: le fonti sono pubbliche e non
richiedono chiavi API.

## Contratto

Lo schema completo è in [`../docs/data-contract.md`](../docs/data-contract.md).
Le fonti e le licenze sono in [`../docs/sources.md`](../docs/sources.md).
