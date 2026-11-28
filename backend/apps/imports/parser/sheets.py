"""Worksheet inspection: which of the nine expected sheets exist and whether they hold data.

The row cache is produced once per sheet from a worksheet so that read-only openpyxl
workbooks are iterated exactly one time.
"""
from __future__ import annotations

from dataclasses import dataclass

from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from .constants import (
    EXPECTED_SHEETS,
    MAX_COLUMNS_PER_SHEET,
    MAX_ROWS_PER_SHEET,
)

STATUS_MISSING = "missing"
STATUS_EMPTY = "empty"
STATUS_POPULATED = "populated"


@dataclass(frozen=True)
class SheetReport:
    name: str
    present: bool
    status: str
    row_count: int
    column_count: int
    expected: bool


def _cell_text(value: object) -> str:
    return "" if value is None else str(value).strip()


def _row_cells(row, row_number: int) -> list[tuple[int, str, object]]:
    """Map one worksheet row to ``(column_index, coordinate, value)`` triples.

    Read-only workbooks fill gaps with ``openpyxl.cell.read_only.EmptyCell``
    objects that expose neither ``column`` nor ``coordinate``; the tuple position
    is the source of truth there, so the coordinate is rebuilt from it.
    """
    cells: list[tuple[int, str, object]] = []
    for index, cell in enumerate(row, start=1):
        column = getattr(cell, "column", None) or index
        coordinate = getattr(cell, "coordinate", None) or (
            f"{get_column_letter(column)}{row_number}"
        )
        cells.append((column, coordinate, getattr(cell, "value", None)))
    return cells


def rows_from_worksheet(ws: Worksheet) -> list[tuple[int, list[tuple[int, str, object]]]]:
    """Materialise ``(row_number, [(column_index, coordinate, value), ...])`` once."""
    rows: list[tuple[int, list[tuple[int, str, object]]]] = []
    for position, row in enumerate(ws.iter_rows(), start=1):
        row_number = (getattr(row[0], "row", None) if row else None) or position
        rows.append((row_number, _row_cells(row, row_number)))
        if len(rows) > MAX_ROWS_PER_SHEET:
            raise ValueError(
                f"sheet exceeds the structural row limit ({MAX_ROWS_PER_SHEET})"
            )
    return rows


def is_empty_rows(rows: list[tuple[int, list[tuple[int, str, object]]]]) -> bool:
    for _, cells in rows:
        for _, _, value in cells:
            if _cell_text(value) != "":
                return False
    return True


def inspect_workbook(workbook) -> list[SheetReport]:
    """Report all nine expected sheets plus any unexpected extra sheet."""
    present = list(workbook.sheetnames)
    reports: list[SheetReport] = []
    for name in EXPECTED_SHEETS + tuple(n for n in present if n not in EXPECTED_SHEETS):
        if name not in present:
            reports.append(
                SheetReport(
                    name=name,
                    present=False,
                    status=STATUS_MISSING,
                    row_count=0,
                    column_count=0,
                    expected=name in EXPECTED_SHEETS,
                )
            )
            continue
        rows = rows_from_worksheet(workbook[name])
        column_count = max((len(cells) for _, cells in rows), default=0)
        if column_count > MAX_COLUMNS_PER_SHEET:
            raise ValueError(
                f"sheet exceeds the structural column limit ({MAX_COLUMNS_PER_SHEET})"
            )
        reports.append(
            SheetReport(
                name=name,
                present=True,
                status=STATUS_EMPTY if is_empty_rows(rows) else STATUS_POPULATED,
                row_count=len(rows),
                column_count=column_count,
                expected=name in EXPECTED_SHEETS,
            )
        )
    return reports
