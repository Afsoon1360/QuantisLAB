"""A14 — significant digits and uncertainty are display-only (015 US3)."""
from __future__ import annotations

import io
from decimal import Decimal

import pytest
from openpyxl import load_workbook

from apps.reporting.models import ReportVersion
from apps.reporting.services import build_workbook
from apps.reporting.services.formatting import format_result, round_significant
from tests.fixtures.report_data import make_report_data

pytestmark = pytest.mark.django_db


def test_rounding_keeps_the_significant_digits_of_a_copy():
    assert round_significant(Decimal("96.0000"), 3) == Decimal("96.0")
    assert round_significant(Decimal("0.004123"), 2) == Decimal("0.0041")
    assert round_significant(Decimal("0"), 3) == Decimal(0)


def test_rounding_never_changes_the_stored_or_reported_value():
    data = make_report_data(raw="96.0000", significant_digits=3)

    display = format_result(
        data.version.value,
        method=data.result.method_version,
        element="Cu",
    )

    assert display["number"] == Decimal("96.0")
    assert display["significant_digits"] == 3
    assert display["value"] == "96.0000000000"
    data.version.refresh_from_db()
    assert data.version.value == Decimal("96.0000000000")
    data.result.refresh_from_db()
    assert data.result.official_value == Decimal("96.0000000000")


def test_the_customer_sheet_writes_the_rounded_copy_only():
    data = make_report_data(raw="96.0000", significant_digits=3)

    sheet = load_workbook(io.BytesIO(build_workbook(data.result_set))).active
    header = [cell.value for cell in sheet[1]]
    cell = sheet.cell(row=5, column=header.index("Cu") + 1)

    assert float(cell.value) == 96.0


def test_without_a_number_policy_the_value_is_written_unchanged():
    data = make_report_data(raw="96.0000")

    sheet = load_workbook(io.BytesIO(build_workbook(data.result_set))).active
    header = [cell.value for cell in sheet[1]]

    assert float(sheet.cell(row=5, column=header.index("Cu") + 1).value) == 96.0


def _internal_sheet(data):
    return load_workbook(
        io.BytesIO(build_workbook(data.result_set, kind=ReportVersion.Kind.INTERNAL))
    ).active


def test_an_empty_uncertainty_is_removed_and_never_zero():
    data = make_report_data(significant_digits=3, uncertainty_text="")

    sheet = _internal_sheet(data)
    header = [cell.value for cell in sheet[4]]
    cell = sheet.cell(row=5, column=header.index("Uncertainty") + 1)

    assert cell.value in (None, "")


def test_the_uncertainty_text_is_written_when_it_exists():
    data = make_report_data(significant_digits=3, uncertainty_text="±0.2 (synthetic)")

    sheet = _internal_sheet(data)
    header = [cell.value for cell in sheet[4]]

    assert sheet.cell(row=5, column=header.index("Uncertainty") + 1).value == (
        "±0.2 (synthetic)"
    )


def test_the_limit_status_is_frozen_in_the_internal_sheet():
    data = make_report_data(raw="0.004", low_report="0.01")

    sheet = _internal_sheet(data)
    header = [cell.value for cell in sheet[4]]

    assert sheet.cell(row=5, column=header.index("Limit status") + 1).value == "below"
