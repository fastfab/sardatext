# Fonti dati

## Competizioni

| Competizione | Fonte primaria | Fallback |
|---|---|---|
| Serie A | Wikipedia, `Serie A 2026-2027` | — |
| Serie B | Wikipedia, `Serie B 2026-2027` | — |
| Serie C Girone B | Wikipedia, `Serie C 2026-2027` | — |
| Serie D Girone G | Diario Sportivo Sardegna | Wikipedia, `Serie D 2026-2027 (gironi G-H-I)` |

### Wikipedia

Accesso tramite API MediaWiki:

```text
https://it.wikipedia.org/w/api.php?action=parse&page=...&prop=text&format=json&formatversion=2
```

Le tabelle di classifica sono `wikitable`; risultati e calendario sono nelle
sezioni `Risultati` e `Calendario`. Contenuti sotto licenza CC BY-SA.

### Diario Sportivo Sardegna

Pagina di riferimento:

```text
https://sardegna.diariosportivo.it/classifiche-e-risultati/2026-2027/Serie%20D/G
```

Tabelle:

- `tab_classifica` — classifica completa.
- `tab_partitegiornata` — partite della giornata corrente o selezionata.

Le singole giornate hanno URL `/classifiche-e-risultati/2026-2027/Serie D/G/{n}/Andata`.
La pagina viene aggiornata dopo le partite, non è live.

## Squadre sarde

- Serie A: Cagliari.
- Serie C Girone B: Torres.
- Serie D Girone G: Budoni, C.O.S. Sarrabus-Ogliastra, Latte Dolce, Monastir, Ossese.

L'elenco è configurazione della pipeline: a fine stagione si aggiorna senza
pubblicare una nuova APK.

## Licenze e uso

- Wikipedia: CC BY-SA; crediti nella pagina `888`.
- Diario Sportivo: utilizzato per uso personale. Prima di una pubblicazione
  sullo store va verificato o concordato l'uso dei contenuti.
- Nessun logo di club, nessun marchio Rai/Televideo: solo testo e colori.
