from __future__ import annotations

from bs4 import BeautifulSoup

from pipeline.sardatext.tables import expand_table


def _grid(html: str) -> list[list[str]]:
    soup = BeautifulSoup(html, "lxml")
    return expand_table(soup.find("table"))


def test_expand_rowspan():
    grid = _grid(
        """
        <table>
          <tr><td rowspan="2">A</td><td>B</td></tr>
          <tr><td>C</td></tr>
        </table>
        """
    )
    assert grid == [["A", "B"], ["A", "C"]]


def test_expand_colspan():
    grid = _grid(
        """
        <table>
          <tr><td colspan="2">A</td><td>B</td></tr>
          <tr><td>C</td><td>D</td><td>E</td></tr>
        </table>
        """
    )
    assert grid == [["A", "A", "B"], ["C", "D", "E"]]


def test_expand_rowspan_and_colspan_together():
    grid = _grid(
        """
        <table>
          <tr><td rowspan="2">A</td><td colspan="2">B</td></tr>
          <tr><td>C</td><td>D</td></tr>
        </table>
        """
    )
    assert grid == [["A", "B", "B"], ["A", "C", "D"]]
