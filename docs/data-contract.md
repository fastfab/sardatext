# Contratto dati — `snapshot.json`

Versione corrente: `schemaVersion: 1`. Ogni modifica incompatibile incrementa la
versione; l'app deve ignorare uno snapshot con versione sconosciuta e mantenere
la cache precedente.

## Struttura

```json
{
  "schemaVersion": 1,
  "generatedAt": "2026-11-27T18:42:00+01:00",
  "season": "2026/27",
  "competitions": [
    {
      "id": "serie-a",
      "name": "SERIE A",
      "shortName": "A",
      "pages": { "results": 202, "standings": 203, "fixtures": 204 },
      "status": "ok",
      "updatedAt": "2026-11-27T18:40:00+01:00",
      "standings": [
        {
          "rank": 1,
          "team": "CAGLIARI",
          "shortName": "CAGLIARI",
          "played": 13,
          "won": 9,
          "drawn": 3,
          "lost": 1,
          "goalsFor": 24,
          "goalsAgainst": 11,
          "goalDifference": 13,
          "points": 30,
          "sardinian": true
        }
      ],
      "lastRound": {
        "number": 13,
        "matches": [
          {
            "home": "CAGLIARI",
            "away": "TORINO",
            "homeShort": "CAGLIARI",
            "awayShort": "TORINO",
            "homeGoals": 1,
            "awayGoals": 1,
            "status": "finished",
            "kickoff": "2026-11-23T18:00:00+01:00"
          }
        ]
      },
      "nextRound": {
        "number": 14,
        "matches": [
          {
            "home": "JUVENTUS",
            "away": "CAGLIARI",
            "homeShort": "JUVENTUS",
            "awayShort": "CAGLIARI",
            "homeGoals": null,
            "awayGoals": null,
            "status": "scheduled",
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
        "team": "CAGLIARI",
        "rank": 1,
        "points": 30,
        "lastResult": "1-1 TORINO"
      }
    ],
    "next": [
      {
        "competitionId": "serie-a",
        "team": "CAGLIARI",
        "opponent": "JUVENTUS",
        "venue": "away",
        "kickoff": "2026-11-30T20:45:00+01:00"
      }
    ]
  }
}
```

## Regole

- `status`: `ok`, `stale` o `error` per ogni competizione.
- `stale = true` a livello di snapshot se una fonte ha fallito e sono stati
  mantenuti i dati dell'ultimo aggiornamento valido.
- `generatedAt` è il momento di produzione dello snapshot; `updatedAt` è il
  momento dell'ultimo dato valido per la competizione.
- I nomi `shortName` devono stare in 12 caratteri e non contenere caratteri
  fuori da `A-Z`, `0-9`, spazio, punto, apostrofo e trattino.
- Le classifiche di Serie A, B e C hanno 20 squadre; la Serie D Girone G ne ha 18.
- Un turno ha 10 partite per A/B/C e 9 per D/G.
- `homeGoals`/`awayGoals` sono `null` per partite non giocate.
- `sardinian: true` per Cagliari, Torres e le squadre sarde del Girone G.

## Validazione

La pipeline non pubblica uno snapshot se:

- una competizione attesa manca o ha un numero di squadre errato;
- una classifica contiene duplicati o punti incoerenti;
- un turno ha un numero di partite diverso da quello atteso;
- `schemaVersion` non è supportato.

In caso di errore parziale, la competizione fallita mantiene l'ultimo dato valido
e viene marcata `stale`; le altre vengono aggiornate normalmente.
