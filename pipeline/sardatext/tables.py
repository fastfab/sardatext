"""Espansione delle tabelle HTML con rowspan e colspan.

BeautifulSoup non "materializza" le celle coperte da rowspan/colspan. Le
tabelle di Wikipedia e Diario Sportivo usano entrambi, soprattutto per le
date raggruppate. Questa funzione ricostruisce una griglia rettangolare di
testi, così i parser possono usare indici di colonna stabili.
"""

from __future__ import annotations

import re

from bs4 import Tag

from .text import clean_text


def _direct_rows(table: Tag) -> list[Tag]:
    rows: list[Tag] = []
    for child in table.children:
        if not isinstance(child, Tag):
            continue
        if child.name == "tr":
            rows.append(child)
        elif child.name in ("thead", "tbody", "tfoot"):
            for row in child.children:
                if isinstance(row, Tag) and row.name == "tr":
                    rows.append(row)
    return rows


def _direct_cells(row: Tag) -> list[Tag]:
    return [
        child
        for child in row.children
        if isinstance(child, Tag) and child.name in ("td", "th")
    ]


def _span(cell: Tag, name: str) -> int:
    value = cell.get(name, 1)
    try:
        span = int(str(value).strip())
    except (TypeError, ValueError):
        return 1
    return span if span > 0 else 1


def cell_text(cell: Tag) -> str:
    return clean_text(cell.get_text(" ", strip=True))


def expand_table(table: Tag) -> list[list[str]]:
    """Restituisce le righe della tabella con le celle espanse."""
    grid: list[list[str]] = []
    pending: dict[int, tuple[int, str]] = {}

    for row_tag in _direct_rows(table):
        cells = iter(_direct_cells(row_tag))
        row: list[str] = []
        col = 0
        current: Tag | None = None

        while True:
            if col in pending:
                remaining, text = pending[col]
                row.append(text)
                if remaining <= 1:
                    del pending[col]
                else:
                    pending[col] = (remaining - 1, text)
                col += 1
                continue

            if current is None:
                current = next(cells, None)
                if current is None:
                    break

            text = cell_text(current)
            rowspan = _span(current, "rowspan")
            colspan = _span(current, "colspan")
            for _ in range(colspan):
                row.append(text)
                if rowspan > 1:
                    pending[col] = (rowspan - 1, text)
                col += 1
            current = None

        # Le ultime colonne possono essere coperte da rowspan che continua
        # anche quando la riga non ha più celle proprie.
        while col in pending:
            remaining, text = pending[col]
            row.append(text)
            if remaining <= 1:
                del pending[col]
            else:
                pending[col] = (remaining - 1, text)
            col += 1

        grid.append(row)

    return grid


def table_text(table: Tag) -> str:
    return clean_text(table.get_text(" ", strip=True))


def row_has_fixture(row: list[str], index: int) -> bool:
    if index >= len(row):
        return False
    return bool(re.search(r"[-–—]", row[index]))
