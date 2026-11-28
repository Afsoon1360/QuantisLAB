"""A03 — repeated readings of the same reference material stay independent."""
from __future__ import annotations

from apps.imports.parser.readings import parse_workbook
from tests.fixtures.synthetic_workbook import build_synthetic_workbook


def test_each_ncs5_reading_keeps_its_own_row_and_time():
    result = parse_workbook(build_synthetic_workbook())
    readings = [r for r in result.readings if r.raw_sample_id == "ncs5"]

    assert len(readings) == 3
    assert sorted(r.row_number for r in readings) == [5, 6, 11]
    assert len({r.read_at_text for r in readings}) == 3
    assert all("2026-11-01 08:" in r.read_at_text for r in readings)


def test_repeated_readings_are_not_merged_or_aggregated():
    result = parse_workbook(build_synthetic_workbook())
    readings = [
        r
        for r in result.readings
        if r.raw_sample_id == "ncs5" and r.sheet == "Corrected Intensities"
    ]

    assert {r.row_number for r in readings} == {5, 6, 11}

    first = next(r for r in readings if r.row_number == 5)
    second = next(r for r in readings if r.row_number == 6)

    assert first.values[0].source_cell != second.values[0].source_cell
    assert first.values[0].numeric_value != second.values[0].numeric_value
    # Each repeat still carries all six measurement columns of its block.
    assert len(first.values) == 6
    assert len(second.values) == 6


def test_reference_material_device_fields_are_kept_verbatim():
    result = parse_workbook(build_synthetic_workbook())
    reading = next(r for r in result.readings if r.raw_sample_id == "ncs5")

    assert reading.device_fields["QC Status"] == "276"
    assert reading.device_fields["Dataset File"] == "synthetic-dataset"
    assert reading.device_fields["Method File"] == "synthetic-method"
