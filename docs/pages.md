# Mappa pagine

## Sequenza orizzontale

```text
100 → 202 → 203 → 204 → 209 → 210 → 211 → 215 → 250 → 257 → 888
```

Le pagine `215`, `250` e `257` hanno due sottopagine, raggiungibili con swipe
verticale, dal tastierino della barra inferiore, con il fasttext `1/2 SU/GIU` o
con i link nella pagina.

## Dettaglio

| Pagina | Titolo | Contenuto |
|---|---|---|
| `100` | SARDATEXT | Indice, data/ora, stato aggiornamento |
| `202` | SERIE A | Risultati dell'ultima giornata |
| `203` | SERIE A | Classifica completa |
| `204` | SERIE A | Prossimo turno |
| `209` | SERIE B | Risultati dell'ultima giornata |
| `210` | SERIE B | Classifica completa |
| `211` | SERIE B | Prossimo turno |
| `215/1` | SERIE C B | Risultati dell'ultima giornata |
| `215/2` | SERIE C B | Classifica completa |
| `250/1` | SARDEGNA | Squadre sarde: campionato, posizione, punti, ultimo risultato |
| `250/2` | SARDEGNA | Prossimo turno delle squadre sarde |
| `257/1` | SERIE D G | Risultati dell'ultima giornata |
| `257/2` | SERIE D G | Classifica completa |
| `888` | FONTI | Fonti, licenze, informazioni sull'aggiornamento |

## Navigazione

- La griglia 40×25 occupa tutto lo spazio sopra la barra inferiore; in portrait
  il testo si estende in altezza fino ai bordi.
- Swipe orizzontale: pagina principale precedente/successiva.
- Swipe verticale: sottopagina precedente/successiva.
- Barra inferiore: mostra `PAGINA nnn` e `SOTTOPAGINA n/m`. Tap sulla pagina
  apre il tastierino a tre cifre; tap sulla sottopagina apre il tastierino
  ridotto, con una cifra per le pagine che ne hanno al massimo nove.
- Tap sul numero di pagina nella testata (`P202`) o sul fasttext `123`: apre il
  keypad delle pagine.
- Nel keypad il numero viene aperto appena digitate le cifre necessarie; `C`
  cancella, `X` chiude. Non c'è un tasto OK separato.
- Fasttext in fondo alla pagina: `<precedente`, `successiva>`, `100 INDICE` (o
  `1/2 SU/GIU`), `123`.
- Tap sui numeri di pagina dell'indice e sui link `CLASSIFICA`, `PROSSIMO
  TURNO`, `SOTTOPAGINA 2`: apre la pagina o la sottopagina indicata.
- Tap sull'orario nella testata: forza il refresh dello snapshot.
- Dalla pagina `100`, in caso di errore, `TOCCA QUI PER RIPROVARE` ripete il
  download.

## Evidenziazione

Le squadre sarde sono colorate in giallo nella classifica e nella pagina `250`.
La legenda `V VITTORIA N PAREGGIO P SCONFITTA` compare nella `250/1`.

## Stati dei dati

- `AGGIORNATO`: snapshot scaricato e tutte le fonti sono fresche.
- `ALCUNE FONTI NON AGGIORNATE`: lo snapshot contiene almeno una competizione
  `stale`, aggiornata con l'ultimo dato valido.
- `DATI IN CACHE`: l'app mostra la copia locale; il refresh è in corso o non è
  disponibile la rete.
- `DATI IN CACHE - OFFLINE`: il download è fallito e l'app usa la cache.
- `DATI NON DISPONIBILI`: non c'è né rete né cache; la pagina `100` permette di
  riprovare.

Il refresh avviene all'apertura e, se l'app resta in background per almeno 60
secondi, al rientro. Non c'è un aggiornamento minuto per minuto.
