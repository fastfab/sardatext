# SARDATEXT

Calcio italiano in stile teletext, con particolare attenzione alle squadre sarde.

SARDATEXT è un'app Android personale: pagine a tre cifre, griglia da 40×25
caratteri, swipe orizzontale tra le pagine e verticale tra le sottopagine. I dati
arrivano da Wikipedia e Diario Sportivo, vengono normalizzati da una pipeline
Python e pubblicati come un unico `snapshot.json` statico.

- Feed dati: <https://fastfab.github.io/sardatext/snapshot.json>
- Stato del feed: <https://fastfab.github.io/sardatext/>
- APK debug: [release `v0.3.2`](https://github.com/fastfab/sardatext/releases/download/v0.3.2/sardatext-debug.apk)

## Stato

- Pipeline dati implementata e coperta da test con fixture congelate.
- Aggiornamento automatico ogni 15 minuti tramite GitHub Actions.
- Pubblicazione su GitHub Pages tramite deploy nativo da Actions.
- App Android completa: pagine `100`-`888`, sottopagine, keypad a tre cifre,
  swipe, cache locale e fallback offline.
- Griglia Teletext a piena altezza in portrait e barra inferiore con pagina e
  sottopagina correnti; tap sulla barra per digitare pagina o sottopagina.
- Test JVM di layout, fasttext e stati dell'app eseguiti nella CI.
- Refresh dello snapshot all'apertura e al rientro dopo almeno 60 secondi.
- Build APK su GitHub Actions; nessuna API a pagamento e nessun segreto
  nell'app.

## Struttura

```text
app/                  App Android (Kotlin + Jetpack Compose)
pipeline/             Raccolta, parsing, validazione e snapshot (Python)
fixtures/             HTML e JSON congelati per i test dei parser
public/               Pagina di stato e snapshot pubblicato su Pages
docs/                 Contratto dati, mappa pagine, fonti
.github/workflows/    Build APK e aggiornamento dati
```

## Pagine

| Pagina | Contenuto |
|---|---|
| `100` | Indice, data/ora, stato aggiornamento |
| `202` | Serie A — risultati |
| `203` | Serie A — classifica |
| `204` | Serie A — prossimo turno |
| `209` | Serie B — risultati |
| `210` | Serie B — classifica |
| `211` | Serie B — prossimo turno |
| `215/1` | Serie C Girone B — risultati |
| `215/2` | Serie C Girone B — classifica |
| `250/1` | Sardegna — squadre sarde |
| `250/2` | Sardegna — prossimo turno |
| `257/1` | Serie D Girone G — risultati |
| `257/2` | Serie D Girone G — classifica |
| `888` | Fonti, licenze, info |

La sequenza orizzontale è:

```text
100 → 202 → 203 → 204 → 209 → 210 → 211 → 215 → 250 → 257 → 888
```

Dettagli in [`docs/pages.md`](docs/pages.md).

## App

- Griglia Teletext 40×25 disegnata su Canvas con font Bedstead, a piena
  larghezza e piena altezza in portrait.
- Swipe orizzontale tra le pagine, verticale tra le sottopagine.
- Barra inferiore con pagina e sottopagina correnti: tap sulla pagina o sulla
  sottopagina per aprire il tastierino e digitare il numero.
- Keypad a due modalità: tre cifre per la pagina, una cifra per la sottopagina
  (si adatta al numero di sottopagine disponibili); invio automatico.
- Tap sulle fasttext e sui numeri di pagina dell'indice.
- Classifiche con punti prima delle partite giocate e colonne `G V N P GF GS`.
- Snapshot scaricato da GitHub Pages e salvato in `filesDir`; se la rete manca,
  l'app usa la cache e lo segnala.
- Refresh all'apertura e al rientro dopo almeno 60 secondi; tap sull'orario
  nella testata per aggiornare subito.

## Installazione (sideload)

1. Scarica `sardatext-debug.apk` dalla
   [release `v0.3.2`](https://github.com/fastfab/sardatext/releases/download/v0.3.2/sardatext-debug.apk).
2. Sul telefono consenti l'installazione da fonti sconosciute per il browser o
   il file manager.
3. Apri SARDATEXT: al primo avvio serve la rete per scaricare lo snapshot; poi
   l'app usa anche la cache locale.

L'APK è firmato con la chiave debug di Android, richiede Android 8.0 o
successivo e non è pubblicato sul Play Store. Firma di release e scheda dello
store sono i passi successivi.

## Dati

- Serie A, Serie B, Serie C Girone B: Wikipedia (CC BY-SA).
- Serie D Girone G: Diario Sportivo Sardegna, con Wikipedia come fallback.
- Nessuna API a pagamento, nessuna chiave segreta nel repository o nell'APK.

La pipeline:

1. scarica le fonti;
2. normalizza nomi, date, orari e risultati;
3. valida classifiche e giornate;
4. mantiene l'ultimo dato valido se una fonte fallisce;
5. scrive `public/snapshot.json` in modo atomico.

Il workflow `update-data` esegue i test, aggiorna lo snapshot e lo pubblica su
GitHub Pages. Il cron è `*/15 * * * *`.

Dettagli in [`docs/data-contract.md`](docs/data-contract.md) e
[`docs/sources.md`](docs/sources.md). Istruzioni della pipeline in
[`pipeline/README.md`](pipeline/README.md).

## Sviluppo

### App Android

Requisiti locali: JDK 17+ e Android SDK. La build ufficiale avviene su GitHub
Actions (runner x86_64), perché l'ambiente di sviluppo attuale è ARM64.

```bash
./gradlew :app:testDebugUnitTest
./gradlew :app:assembleDebug
```

L'APK di debug viene pubblicato come artifact del workflow `build-apk`.

### Pipeline

```bash
python3 -m venv .venv
.venv/bin/pip install -r pipeline/requirements-dev.txt
.venv/bin/python -m pytest pipeline/tests -q

# snapshot di prova dalle fixture
.venv/bin/python -m pipeline.build_snapshot \
  --fixtures --today 2026-11-27 \
  --output /tmp/snapshot.json

# snapshot live
.venv/bin/python -m pipeline.build_snapshot \
  --output public/snapshot.json
```

## Licenze

Il codice dell'app non ha ancora una licenza esplicita. I contenuti delle fonti
mantengono le rispettive licenze; i crediti sono nella pagina `888` dell'app.
Il font Bedstead è pubblico dominio / CC0 1.0: attribuzione in
[`docs/licenses/bedstead.txt`](docs/licenses/bedstead.txt).
Nessun logo di club, nessun marchio Rai/Televideo: solo testo e colori.
