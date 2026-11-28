"""A01 — the nine named sheets are recognised and empty sheets never break the import."""
from __future__ import annotations

from apps.imports.parser.constants import EXPECTED_SHEETS
from apps.imports.parser.readings import parse_workbook
from apps.imports.parser.sheets import (
    STATUS_EMPTY,
    STATUS_MISSING,
    STATUS_POPULATED,
    inspect_workbook,
)
from tests.fixtures.synthetic_workbook import build_synthetic_workbook


def test_all_nine_sheets_are_reported():
    reports = inspect_workbook(build_synthetic_workbook())
    names = [report.name for report in reports]

    assert names[:9] == list(EXPECTED_SHEETS)
    assert all(report.present for report in reports[:9])

    by_name = {report.name: report for report in reports}
    assert by_name["Internal Standards"].status == STATUS_EMPTY
    assert by_name["QC"].status == STATUS_EMPTY
    assert by_name["Calibration Curves"].status == STATUS_EMPTY
    assert by_name["Conc. in Calib Units"].status == STATUS_POPULATED
    assert by_name["Conc. in Sample Units"].status == STATUS_POPULATED


def test_empty_sheets_do_not_block_parsing():
    result = parse_workbook(build_synthetic_workbook())

    assert result.parser_version
    assert result.readings
    assert result.values
    assert [issue for issue in result.issues if issue.severity == "error"] == []

    parsed_sheets = {reading.sheet for reading in result.readings}
    assert "Internal Standards" not in parsed_sheets
    assert "QC" not in parsed_sheets
    assert "Corrected Intensities" in parsed_sheets


def test_missing_sheet_is_reported_but_other_sheets_still_parse():
    workbook = build_synthetic_workbook(drop_sheets=("QC",))
    reports = inspect_workbook(workbook)

    by_name = {report.name: report for report in reports}
    assert by_name["QC"].present is False
    assert by_name["QC"].status == STATUS_MISSING

    result = parse_workbook(workbook)
    assert result.readings
