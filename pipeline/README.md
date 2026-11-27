# Pipeline dati

Questa directory conterrà lo script Python che:

1. scarica le pagine di Wikipedia e Diario Sportivo;
2. estrae classifiche, risultati e prossimo turno;
3. normalizza tutto nello schema descritto in [`../docs/data-contract.md`](../docs/data-contract.md);
4. valida i conteggi e produce `public/snapshot.json`.

Stato: da implementare (fase 0, spike parser).

## Fonti

- Wikipedia: `action=parse&prop=text` per Serie A, B e C Girone B.
- Diario Sportivo: pagina `Serie D/G` per classifica e giornata.
- Fallback D/G: Wikipedia `Serie D 2026-2027 (gironi G-H-I)`.

## Comandi previsti

```bash
python -m venv .venv
.venv/bin/pip install -r pipeline/requirements.txt
.venv/bin/python -m pipeline.build_snapshot --output public/snapshot.json
```

I test dei parser useranno gli HTML congelati in `../fixtures/`.
