# Fixtures

HTML e JSON congelati delle fonti, usati dai test dei parser. I test non
accedono alla rete.

## Contenuto

```text
fixtures/
├── wikipedia/
│   ├── serie-a-2026-27.json       risposta API MediaWiki
│   ├── serie-b-2026-27.json
│   ├── serie-c-2026-27.json       contiene i tre gironi; i test usano Girone B
│   └── serie-d-2026-27.json       contiene i gironi G-H-I; i test usano Girone G
└── diario/
    ├── serie-d-g-2026-27-round-13.html
    └── serie-d-g-2026-27-round-14.html
```

Le fixture sono state scaricate il 27/11/2026, stagione 2026/27.

## Casi coperti

- Serie A: 12ª conclusa, 13ª in corso con una partita giocata e nove da giocare.
- Serie B: 13ª conclusa, 14ª da giocare; Juve Stabia con penalizzazione.
- Serie C/B: 15ª conclusa, 16ª da giocare; Pescara e Torres a pari merito al
  3° posto.
- Serie D/G Wikipedia: classifica ferma all'11ª, calendario con risultati fino
  alla 13ª; serve a testare il fallback e lo stato `stale`.
- Diario 13ª: giornata conclusa, classifica dopo 13.
- Diario 14ª: giornata da giocare il 29/11/2026, classifica dopo 13.

## Regole

- Una fixture per competizione e per tipo di pagina.
- Niente dati personali.
- I file devono restare sufficientemente completi da riprodurre i casi limite:
  giornata non ancora giocata, partita rinviata, classifica con pari punti,
  penalizzazioni e turni spezzati.
- Quando una fonte cambia struttura, si aggiunge una nuova fixture e si
  aggiorna il test; non si sovrascrive quella vecchia senza motivo.
