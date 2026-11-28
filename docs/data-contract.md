# Contratto dati — `snapshot.json`

Versione corrente: `schemaVersion: 1`. Ogni modifica incompatibile incrementa la
versione; l'app ignora uno snapshot con versione sconosciuta e mantiene la cache
precedente.

Lo snapshot è pubblicato su GitHub Pages:

```text
https://fastfab.github.io/sardatext/snapshot.json
```

## Struttura

```json
{
  "schemaVersion": 1,
  "generatedAt": "2026-11-27T18:42:00+01:00",
  "season": "2026/27",
  "stale": false,
  "competitions": [
    {
      "id": "serie-a",
      "name": "SERIE A",
      "shortName": "SERIE A",
      "pages": { "results": 202, "standings": 203, "fixtures": 204 },
      "status": "ok",
      "source": "wikipedia",
      "updatedAt": "2026-11-27T18:40:00+01:00",
      "standings": [
        {
          "rank": 10,
          "team": "Cagliari",
          "shortName": "CAGLIARI",
          "played": 12,
          "won": 5,
          "drawn": 1,
          "lost": 6,
          "goalsFor": 16,
          "goalsAgainst": 18,
          "goalDifference": -2,
          "points": 16,
          "sardinian": true
        }
      ],
      "lastRound": {
        "number": 12,
        "matches": [
          {
            "home": "Como",
            "away": "Cagliari",
            "homeShort": "COMO",
            "awayShort": "CAGLIARI",
            "homeGoals": 2,
            "awayGoals": 0,
            "status": "finished",
            "date": "2026-11-21",
            "kickoff": null
          }
        ]
      },
      "nextRound": {
        "number": 13,
        "matches": [
          {
            "home": "Cagliari",
            "away": "Milan",
            "homeShort": "CAGLIARI",
            "awayShort": "MILAN",
            "homeGoals": null,
            "awayGoals": null,
            "status": "scheduled",
            "date": "2026-11-30",
            "kickoff": "2026-11-30T20:45:00+01:00"
          }
        ]
      }
    }
  ],
  "sardinia": {
    "teams": [
      {
        "competitionId": "serie-a",
        "team": "Cagliari",
        "shortName": "CAGLIARI",
        "rank": 10,
        "points": 16,
        "played": 12,
        "lastMatch": {
          "round": 12,
          "home": "Como",
          "away": "Cagliari",
          "homeShort": "COMO",
          "awayShort": "CAGLIARI",
          "homeGoals": 2,
          "awayGoals": 0,
          "venue": "away",
          "opponent": "Como",
          "opponentShort": "COMO",
          "score": "2-0",
          "outcome": "P",
          "text": "COMO-CAGLIARI 2-0",
          "date": "2026-11-21",
          "kickoff": null
        },
        "next": {
          "round": 13,
          "team": "Cagliari",
          "teamShort": "CAGLIARI",
          "opponent": "Milan",
          "opponentShort": "MILAN",
          "venue": "home",
          "text": "CAGLIARI-MILAN",
          "date": "2026-11-30",
          "kickoff": "2026-11-30T20:45:00+01:00"
        }
      }
    ]
  }
}
```

## Campi

### Radice

| Campo | Tipo | Note |
|---|---|---|
| `schemaVersion` | intero | Versione del contratto. |
| `generatedAt` | stringa ISO 8601 | Momento di produzione dello snapshot, con offset italiano. |
| `season` | stringa | Stagione calcistica, ad esempio `2026/27`. |
| `stale` | booleano | `true` se almeno una competizione non è `ok`. |
| `competitions` | array | Sempre nell'ordine A, B, C/B, D/G. |
| `sardinia` | oggetto | Payload già pronto per la pagina `250`. |

### Competizione

| Campo | Tipo | Note |
|---|---|---|
| `id` | stringa | `serie-a`, `serie-b`, `serie-c-b`, `serie-d-g`. |
| `name` | stringa | Nome esteso, ad esempio `SERIE C GIRONE B`. |
| `shortName` | stringa | Nome breve per la griglia. |
| `pages` | oggetto | Mappa `results`/`standings`/`fixtures` verso i numeri di pagina. |
| `status` | stringa | `ok`, `stale` o `error`. |
| `source` | stringa | `wikipedia`, `diario` o `wikipedia-fallback`. |
| `updatedAt` | stringa ISO 8601 | Ultimo aggiornamento valido della competizione. |
| `standings` | array | Classifica completa. |
| `lastRound` | oggetto o `null` | Ultima giornata con almeno un risultato. |
| `nextRound` | oggetto o `null` | Prima giornata con almeno una partita da giocare. |
| `note` | stringa | Opzionale; presente solo quando serve spiegare uno stato `stale`. |

Durante un turno spezzato `lastRound` e `nextRound` possono avere lo stesso
`number`: la pagina risultati mostra le partite già concluse, quella del
prossimo turno mostra quelle ancora da giocare. L'app deve filtrare per
`status`, non assumere che `lastRound` contenga solo partite finite.

### Classifica

| Campo | Tipo | Note |
|---|---|---|
| `rank` | intero | Posizione. Può essere condivisa (es. Serie C/B). |
| `team` | stringa | Nome canonico, con accenti (es. `Südtirol`). |
| `shortName` | stringa | Massimo 12 caratteri, solo `A-Z`, `0-9`, spazio, punto, apostrofo, trattino. |
| `played` | intero | Partite giocate (`G`). |
| `won` | intero | Vittorie (`V`). |
| `drawn` | intero | Pareggi (`N`). |
| `lost` | intero | Sconfitte (`P`). |
| `goalsFor` | intero | Gol fatti (`GF`). |
| `goalsAgainst` | intero | Gol subiti (`GS`). |
| `goalDifference` | intero | Differenza reti. |
| `points` | intero | Punti. Può includere penalizzazioni. |
| `sardinian` | booleano | `true` per le squadre seguite nella pagina `250`. |

### Giornata e partita

| Campo | Tipo | Note |
|---|---|---|
| `number` | intero | Numero assoluto di giornata (1–38 per A/B/C, 1–34 per D/G). |
| `matches` | array | 10 partite per A/B/C, 9 per D/G. |
| `home` / `away` | stringa | Nomi canonici. |
| `homeShort` / `awayShort` | stringa | Nomi brevi per la griglia. |
| `homeGoals` / `awayGoals` | intero o `null` | `null` se la partita non è conclusa. |
| `status` | stringa | `finished`, `scheduled` o `postponed`. |
| `date` | stringa `YYYY-MM-DD` o `null` | Data locale italiana. |
| `kickoff` | stringa ISO 8601 o `null` | Data e ora con offset `Europe/Rome`; `null` se la fonte non espone l'orario (Diario Sportivo). |

### Sardegna

`teams` contiene, nell'ordine configurato, Cagliari, Torres e le cinque squadre
sarde della Serie D/G. Ogni voce ripete i dati di classifica e aggiunge:

| Campo | Tipo | Note |
|---|---|---|
| `lastMatch` | oggetto o `null` | Ultima partita conclusa, anche in una giornata precedente. |
| `lastMatch.venue` | stringa | `home` o `away`. |
| `lastMatch.outcome` | stringa | `V`, `N` o `P` dal punto di vista della squadra sarda. |
| `lastMatch.text` | stringa | Testo pronto per la griglia, es. `COMO-CAGLIARI 2-0`. |
| `next` | oggetto o `null` | Prossima partita non ancora giocata. |
| `next.venue` | stringa | `home` o `away`. |
| `next.text` | stringa | Testo pronto per la griglia, es. `CAGLIARI-MILAN`. |

## Regole di validazione

La pipeline non pubblica uno snapshot se:

- una competizione attesa manca, è duplicata o ha un numero di squadre errato;
- una classifica contiene squadre duplicate o nomi brevi duplicati;
- `played` non è uguale a `won + drawn + lost`;
- `goalDifference` non è uguale a `goalsFor - goalsAgainst`;
- le posizioni non sono ordinate in modo non decrescente;
- una giornata selezionata non ha il numero atteso di partite;
- una squadra compare più di una volta nella stessa giornata;
- una partita conclusa non ha entrambi i gol, oppure una partita non conclusa
  ha gol valorizzati;
- una data o un orario non è valido;
- una squadra sarda configurata è presente in classifica ma manca dal payload
  `sardinia`.

Non vengono invece validati:

- l'unicità della posizione, perché la Serie C/B può avere pari merito;
- `points = 3 * won + drawn`, perché la Serie B può avere penalizzazioni.

## Cache e stati

Il workflow scarica lo snapshot precedente da GitHub Pages e lo passa alla
pipeline con `--previous`. Se una fonte fallisce:

1. la competizione interessata viene ricostruita dallo snapshot precedente;
2. `status` diventa `stale`;
3. `updatedAt` resta quello dell'ultimo dato valido;
4. `note` spiega il motivo;
5. `stale` a livello di radice diventa `true`.

Se non esiste uno snapshot precedente utilizzabile, la build fallisce e non
pubblica dati parziali. La scrittura del file è atomica.

La Serie D/G usa Diario Sportivo come fonte primaria. Se Diario non è
disponibile, la pipeline prova il fallback Wikipedia e marca la competizione
`stale`, perché la classifica Wikipedia può essere più vecchia dei risultati.
