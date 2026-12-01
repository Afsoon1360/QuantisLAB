"""Row- and block-level parsing of one sheet.

A sheet may contain several table blocks, each introduced by its own header row. Every
value is attached to the active header of its own block (spec v2.1 §2.1 / §6.2).
No interpretation of QC status codes, no QC evaluation, no correction, no unit
conversion happens here.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from decimal import Decimal

from .constants import DEVICE_FIELD_LABELS, MIN_HEADER_CELLS, PARSER_VERSION
from .header_map import HeaderInfo, parse_header
from .sheets import rows_from_worksheet
from .values import EMPTY, MEASUREMENT_STATES, classify_value

SEVERITY_INFO = "info"
SEVERITY_WARNING = "warning"
SEVERITY_ERROR = "error"

KIND_UNKNOWN = "unknown"

Row = tuple[int, list[tuple[int, str, object]]]


@dataclass(frozen=True)
class ParsedIssue:
    severity: str
    code: str
    sheet: str
    cell: str
    message: str


@dataclass
class ParsedValue:
    element: str
    wavelength_nm: Decimal
    unit: str | None
    active_header: str
    raw_text: str
    numeric_value: Decimal | None
    value_state: str
    source_sheet: str
    source_row: int
    source_column: int
    source_cell: str


@dataclass
class ParsedReading:
    sheet: str
    row_number: int
    sequence_no: int
    raw_sample_id: str
    read_at_text: str
    device_fields: dict[str, str] = field(default_factory=dict)
    values: list[ParsedValue] = field(default_factory=list)


@dataclass
class SheetParseResult:
    sheet: str
    readings: list[ParsedReading] = field(default_factory=list)
    issues: list[ParsedIssue] = field(default_factory=list)
    header_rows: list[int] = field(default_factory=list)

    @property
    def block_count(self) -> int:
        return len(self.header_rows)


@dataclass
class ParseResult:
    parser_version: str
    sheets: list  # list[SheetReport]
    readings: list[ParsedReading]
    issues: list[ParsedIssue]

    @property
    def values(self) -> list[ParsedValue]:
        return [value for reading in self.readings for value in reading.values]


@dataclass(frozen=True)
class _Block:
    header_row: int
    headers: dict[int, HeaderInfo]
    labels: dict[int, str]


def _text(value: object) -> str:
    return "" if value is None else str(value).strip()


def _header_and_labels(
    cells: Iterable[tuple[int, str, object]],
) -> tuple[dict[int, HeaderInfo], dict[int, str]]:
    headers: dict[int, HeaderInfo] = {}
    labels: dict[int, str] = {}
    for column, _, value in cells:
        info = parse_header(value)
        if info is not None:
            headers[column] = info
        elif isinstance(value, str) and value.strip():
            labels[column] = value.strip()
    return headers, labels


def parse_sheet_rows(sheet_name: str, rows: list[Row]) -> SheetParseResult:
    """Parse a single sheet's cached rows into readings with full provenance."""
    result = SheetParseResult(sheet=sheet_name)
    block: _Block | None = None
    sequence_no = 0

    for row_number, cells in rows:
        if not any(_text(value) != "" for _, _, value in cells):
            continue

        headers, labels = _header_and_labels(cells)
        if len(headers) >= MIN_HEADER_CELLS:
            block = _Block(header_row=row_number, headers=headers, labels=labels)
            result.header_rows.append(row_number)
            continue

        if block is None:
            continue

        device_fields: dict[str, str] = {}
        for column, _, value in cells:
            label = block.labels.get(column)
            if label is None:
                continue
            if label in DEVICE_FIELD_LABELS or label.lower() in {
                item.lower() for item in DEVICE_FIELD_LABELS
            }:
                device_fields[label] = _text(value)

        values: list[ParsedValue] = []
        has_measurement = False
        for column, coordinate, value in cells:
            header = block.headers.get(column)
            if header is None:
                continue
            classified = classify_value(value)
            if classified.value_state != EMPTY:
                has_measurement = True
            values.append(
                ParsedValue(
                    element=header.element,
                    wavelength_nm=header.wavelength_nm,
                    unit=header.unit,
                    active_header=header.raw_text,
                    raw_text=classified.raw_text,
                    numeric_value=classified.numeric_value,
                    value_state=classified.value_state,
                    source_sheet=sheet_name,
                    source_row=row_number,
                    source_column=column,
                    source_cell=coordinate,
                )
            )

        # A row inside a block without any measurement value is structural text (for
        # example the label "Calibration Curves"), not a customer sample.
        if not has_measurement:
            continue

        sequence_no += 1
        result.readings.append(
            ParsedReading(
                sheet=sheet_name,
                row_number=row_number,
                sequence_no=sequence_no,
                raw_sample_id=(
                    device_fields.get("Sample Id")
                    or device_fields.get("sample id")
                    or ""
                ),
                read_at_text=(
                    device_fields.get("Acquisition Time")
                    or device_fields.get("acquisition time")
                    or ""
                ),
                device_fields=device_fields,
                values=values,
            )
        )

    if result.readings:
        result.issues.append(
            ParsedIssue(
                severity=SEVERITY_INFO,
                code="row_kind_unknown",
                sheet=sheet_name,
                cell="",
                message=(
                    "نوع ردیف از ستون صریح فایل تعیین نشد؛ همهٔ ردیف‌ها با نوع «نامشخص» ثبت "
                    "شدند و تعیین نوع، تصمیم ثبت‌شدهٔ کارشناس است."
                ),
            )
        )

    if block is None:
        result.issues.append(
            ParsedIssue(
                severity=SEVERITY_INFO,
                code="no_header_block",
                sheet=sheet_name,
                cell="",
                message="در این شیت هیچ سرستون اندازه‌گیری شناسایی نشد.",
            )
        )
    return result


def parse_workbook(workbook) -> ParseResult:
    """Parse every sheet of an open workbook without any scientific interpretation."""
    from .sheets import inspect_workbook

    sheet_reports = inspect_workbook(workbook)
    readings: list[ParsedReading] = []
    issues: list[ParsedIssue] = []

    for report in sheet_reports:
        if not report.expected or not report.present or report.status != "populated":
            continue
        sheet_result = parse_sheet_rows(
            report.name, rows_from_worksheet(workbook[report.name])
        )
        readings.extend(sheet_result.readings)
        issues.extend(sheet_result.issues)

    return ParseResult(
        parser_version=PARSER_VERSION,
        sheets=sheet_reports,
        readings=readings,
        issues=issues,
    )


__all__ = [
    "KIND_UNKNOWN",
    "MEASUREMENT_STATES",
    "ParseResult",
    "ParsedIssue",
    "ParsedReading",
    "ParsedValue",
    "SheetParseResult",
    "parse_sheet_rows",
    "parse_workbook",
]
