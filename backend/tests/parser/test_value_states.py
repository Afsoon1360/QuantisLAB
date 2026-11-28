"""A23 — text, "<", ">", blank and negative cells keep distinct meanings."""
from __future__ import annotations

from decimal import Decimal

from apps.imports.parser.readings import parse_workbook
from apps.imports.parser.values import (
    EMPTY,
    GREATER_THAN,
    LESS_THAN,
    NEGATIVE,
    NUMERIC,
    PARSE_ERROR,
    TEXT,
    ZERO,
    classify_value,
)
from tests.fixtures.synthetic_workbook import build_synthetic_workbook


def _s1_values():
    result = parse_workbook(build_synthetic_workbook())
    reading = next(
        r for r in result.readings
        if r.raw_sample_id == "s1" and r.sheet == "Corrected Intensities" and r.row_number == 7
    )
    return {(v.element, str(v.wavelength_nm)): v for v in reading.values}


def test_less_than_keeps_bound_and_state():
    value = _s1_values()[("Al", "396.153")]
    assert value.value_state == LESS_THAN
    assert value.raw_text == "<0.01"
    assert value.numeric_value == Decimal("0.01")


def test_greater_than_keeps_bound_and_state():
    value = _s1_values()[("Ag", "328.068")]
    assert value.value_state == GREATER_THAN
    assert value.raw_text == ">20"
    assert value.numeric_value == Decimal("20")


def test_text_is_not_a_number():
    value = _s1_values()[("Al", "308.215")]
    assert value.value_state == TEXT
    assert value.raw_text == "n.a."
    assert value.numeric_value is None


def test_negative_is_preserved_not_zeroed():
    value = _s1_values()[("Cd", "228.802")]
    assert value.value_state == NEGATIVE
    assert value.numeric_value == Decimal("-0.5")


def test_zero_stays_zero_and_is_distinct_from_blank():
    values = _s1_values()
    zero = values[("Pb", "220.353")]
    blank = values[("Zn", "213.856")]

    assert zero.value_state == ZERO
    assert zero.numeric_value == Decimal("0")
    assert blank.value_state == EMPTY
    assert blank.numeric_value is None
    assert blank.raw_text == ""


def test_classifier_states_are_mutually_exclusive():
    assert classify_value(3.5).value_state == NUMERIC
    assert classify_value("< 0.05").value_state == LESS_THAN
    assert classify_value("> 100").value_state == GREATER_THAN
    assert classify_value("1.2.3").value_state == PARSE_ERROR
    assert classify_value("").value_state == EMPTY
    assert classify_value(None).value_state == EMPTY
    assert classify_value("--").value_state == PARSE_ERROR
    assert classify_value("E1").value_state == TEXT
    assert classify_value(0).value_state == ZERO
