"""A07 — an empty Internal Standards sheet never implies an internal-standard correction."""
from __future__ import annotations

from apps.imports.parser.readings import parse_workbook
from apps.imports.parser.sheets import STATUS_EMPTY, inspect_workbook
from tests.fixtures.synthetic_workbook import build_synthetic_workbook


def test_internal_standards_sheet_is_reported_empty():
    reports = {r.name: r for r in inspect_workbook(build_synthetic_workbook())}
    assert reports["Internal Standards"].present is True
    assert reports["Internal Standards"].status == STATUS_EMPTY


def test_no_reading_or_value_comes_from_internal_standards():
    result = parse_workbook(build_synthetic_workbook())

    assert [r for r in result.readings if r.sheet == "Internal Standards"] == []
    assert [v for v in result.values if v.source_sheet == "Internal Standards"] == []


def test_parser_makes_no_claim_about_internal_standard_correction():
    result = parse_workbook(build_synthetic_workbook())

    combined = " ".join(issue.message for issue in result.issues).lower()
    assert "internal standard" not in combined
    # No field, state or reading may assert that an internal-standard correction happened.
    for reading in result.readings:
        assert "corrected" not in " ".join(reading.device_fields).lower()
        assert set(reading.device_fields) <= {
            "Sample Id",
            "R",
            "Acquisition Time",
            "QC Status",
            "Dataset File",
            "Method File",
        }
