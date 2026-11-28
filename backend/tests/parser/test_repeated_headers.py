"""A02 — values stay attached to the header of their own block when headers repeat."""
from __future__ import annotations

from decimal import Decimal

from apps.imports.parser.readings import parse_workbook
from apps.imports.parser.values import NUMERIC
from tests.fixtures.synthetic_workbook import build_synthetic_workbook


def _value_at(result, row: int, element: str, wavelength: str, unit: str):
    for value in result.values:
        if (
            value.source_row == row
            and value.element == element
            and str(value.wavelength_nm) == wavelength
            and value.unit == unit
        ):
            return value
    raise AssertionError(f"no value {element} {wavelength} ({unit}) at row {row}")


def test_second_block_values_use_their_own_header():
    result = parse_workbook(build_synthetic_workbook())

    calib_ca = _value_at(result, 10, "Ca", "317.933", "ppm")
    second_ca = _value_at(result, 10, "Ca", "393.366", "ppm")
    iron = _value_at(result, 10, "Fe", "259.940", "mg/L")

    assert calib_ca.numeric_value == Decimal("12.5")
    assert second_ca.numeric_value == Decimal("12.7")
    assert iron.numeric_value == Decimal("0.8")
    assert calib_ca.value_state == NUMERIC
    assert second_ca.value_state == NUMERIC

    # Two calcium wavelengths from different columns of the same block stay separate.
    assert calib_ca.source_column != second_ca.source_column
    assert calib_ca.active_header == "Ca 317.933 (ppm)"
    assert second_ca.active_header == "Ca 393.366 (ppm)"


def test_first_block_same_element_two_wavelengths_stay_separate():
    result = parse_workbook(build_synthetic_workbook())

    al_396 = _value_at(result, 5, "Al", "396.153", "wt%")
    al_308 = _value_at(result, 5, "Al", "308.215", "wt%")

    assert al_396.source_cell != al_308.source_cell
    assert al_396.numeric_value != al_308.numeric_value


def test_no_value_is_attached_to_a_wavelength_from_another_block():
    result = parse_workbook(build_synthetic_workbook())

    wrong = [v for v in result.values if v.element == "Ca" and str(v.wavelength_nm) == "396.153"]
    assert wrong == []

    # Block 1 columns end at F; block 2 measurement columns start at C.
    first_block_rows = {row for row in range(4, 8)}
    for value in result.values:
        assert value.active_header
        assert value.source_cell
        if value.source_row in first_block_rows and value.source_sheet == "Corrected Intensities":
            assert value.element in {"Al", "Ag", "Cd", "Pb", "Zn"}
