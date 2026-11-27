# SARDATEXT

Calcio italiano in stile teletext, con particolare attenzione alle squadre sarde.

SARDATEXT è un'app Android personale: pagine a tre cifre, griglia da 40×25 caratteri,
swipe orizzontale tra le pagine e verticale tra le sottopagine. I dati arrivano da
Wikipedia e Diario Sportivo, vengono normalizzati da una pipeline Python e pubblicati
come un unico `snapshot.json` statico.

## Stato

Scaffold iniziale. L'app mostra la pagina `100` con dati segnaposto; la pipeline dati
e le pagine di campionato saranno aggiunte nelle fasi successive.

## Struttura

```text
app/                  App Android (Kotlin + Jetpack Compose)
pipeline/             Raccolta, parsing, validazione e snapshot (Python)
fixtures/             HTML e JSON congelati per i test dei parser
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

## Sviluppo

Requisiti locali: JDK 17+ e Android SDK. La build ufficiale avviene su GitHub Actions
(runner x86_64), perché l'ambiente di sviluppo attuale è ARM64.

```bash
./gradlew :app:assembleDebug
```

L'APK di debug viene pubblicato come artifact del workflow `build-apk`.

## Dati

- Serie A, Serie B, Serie C Girone B: Wikipedia (CC BY-SA).
- Serie D Girone G: Diario Sportivo Sardegna, con Wikipedia come fallback.
- Nessuna API a pagamento, nessuna chiave segreta nell'APK.

Dettagli in [`docs/sources.md`](docs/sources.md) e [`docs/data-contract.md`](docs/data-contract.md).

## Licenze

Il codice dell'app non ha ancora una licenza esplicita. I contenuti delle fonti
mantengono le rispettive licenze; i crediti saranno nella pagina `888`.
