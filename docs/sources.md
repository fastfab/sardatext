# Fonti dati

## Competizioni

| Competizione | Fonte primaria | Fallback |
|---|---|---|
| Serie A | Wikipedia, `Serie A 2026-2027` | — |
| Serie B | Wikipedia, `Serie B 2026-2027` | — |
| Serie C Girone B | Wikipedia, `Serie C 2026-2027`, sezione `Girone B` | — |
| Serie D Girone G | Diario Sportivo Sardegna | Wikipedia, `Serie D 2026-2027 (gironi G-H-I)`, sezione `Girone G` |

La pipeline gira ogni 15 minuti su GitHub Actions. Ogni aggiornamento fa poche
richieste: una per A, una per B, una per C/B e tre o quattro per la D/G.

## Wikipedia

Accesso tramite API MediaWiki, senza scraping della pagina web:

```text
https://it.wikipedia.org/w/api.php?action=parse&page=...&prop=text&format=json&formatversion=2&redirects=1
```

Le pagine contengono:

- una tabella `wikitable` di classifica con colonne `Pos`, `Squadra`, `Pt`, `G`,
  `V`, `N`, `P`, `GF`, `GS`, `DR`;
- tabelle di calendario a tre colonne (data, partita, risultato/orario) oppure a
  cinque colonne (andata e ritorno affiancati).

Il parser espande `rowspan` e `colspan`, riconosce le date italiane abbreviate
(`29 nov.`, `1º nov.`, `4 apr.`) e inferisce l'anno dalla stagione. Gli orari
sono convertiti in ISO 8601 con offset `Europe/Rome`.

La sezione `Girone B` della Serie C è delimitata dall'omonimo heading; il
fallback della Serie D/G usa la sezione `Girone G`. I titoli MediaWiki recenti
avvolgono gli heading in un `div.mw-heading`, quindi il parser estrae la sezione
dal wrapper e non dal solo `<h2>`.

Contenuti sotto licenza CC BY-SA. I crediti sono nella pagina `888` dell'app.

## Diario Sportivo Sardegna

Pagina base:

```text
https://sardegna.diariosportivo.it/classifiche-e-risultati/2026-2027/Serie%20D/G
```

La pagina base mostra la giornata corrente o la prossima. Le singole giornate
hanno URL:

```text
https://sardegna.diariosportivo.it/classifiche-e-risultati/2026-2027/Serie%20D/G/{n}/Andata
https://sardegna.diariosportivo.it/classifiche-e-risultati/2026-2027/Serie%20D/G/{n}/Ritorno
```

Tabelle usate:

- `tab_classifica` — classifica completa, con colonne totali, casa e trasferta;
- `tab_partitegiornata` — le nove partite della giornata.

Le giornate di ritorno sono numerate da 1. Per un girone a 18 squadre la
giornata assoluta è:

```text
Andata:  n
Ritorno: n + 17
```

Quindi la prima di ritorno è la 18ª assoluta e l'ultima è la 34ª.

Diario non espone l'orario nelle tabelle: lo snapshot usa `date` e lascia
`kickoff: null`. La classifica della pagina base è quella aggiornata all'ultima
giornata conclusa.

Per l'ultimo risultato delle squadre sarde la pipeline scarica anche le due
giornate precedenti. Con 18 squadre una squadra riposa una volta ogni 17 turni,
quindi due giornate bastano a coprire un turno di riposo. Se la pagina base è
già completamente conclusa, la pipeline scarica anche la giornata successiva
per popolare `nextRound`.

### Fallback

Se Diario non è raggiungibile o cambia struttura, la pipeline usa la voce
Wikipedia della Serie D e marca la competizione `stale`. La classifica
Wikipedia può essere più vecchia dei risultati: la nota nello snapshot indica a
quale giornata è ferma la classifica. Il fallback non è equivalente alla fonte
primaria e serve solo a non perdere il feed.

## Squadre sarde

- Serie A: Cagliari.
- Serie C Girone B: Torres.
- Serie D Girone G: Budoni, C.O.S. Sarrabus-Ogliastra, Latte Dolce, Monastir,
  Ossese.

L'elenco è configurazione della pipeline (`pipeline/sardatext/config.py`): a
fine stagione si aggiorna senza pubblicare una nuova APK.

## Nomi e alias

Le fonti usano denominazioni diverse. La pipeline normalizza:

- `Sarnese 1926` → `Sarnese`;
- `Monastir 1983` → `Monastir`;
- `C.O.S. Sarrabus-Ogliastra` → `COS Sarrabus Ogliastra`;
- `Polisportiva Ossese` → `Ossese`;
- `Città di Anagni` → `Anagni`;
- `Vigor Campagnano Gialloblù` → `Vigor Campagnano`;
- `Sudtirol` → `Südtirol`.

I nomi brevi per la griglia 40×25 sono in `TEAM_SHORT_NAMES`, ad esempio
`VIGOR CAMP.`, `LATTE D.`, `ATL. LODIG.`, `COS`.

## Licenze e uso

- Wikipedia: CC BY-SA; crediti nella pagina `888`.
- Diario Sportivo: utilizzato per uso personale. Prima di una pubblicazione
  sullo store va verificato o concordato l'uso dei contenuti.
- Font Bedstead: pubblico dominio / CC0 1.0, basato sul generatore Teletext
  SAA5050. Attribuzione e riferimenti in
  [`licenses/bedstead.txt`](licenses/bedstead.txt); crediti anche nella pagina
  `888`.
- Nessun logo di club, nessun marchio Rai/Televideo: solo testo e colori.
- Nessuna chiave API o credenziale è presente nel repository o nell'APK.
