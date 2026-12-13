"""A14/A23 — ``<``, ``>``, negative and zero follow the approved policy only (015)."""
from __future__ import annotations

import io
import uuid
from decimal import Decimal

import pytest
from openpyxl import load_workbook

from apps.reporting.models import ReportVersion
from apps.reporting.services import build_workbook
from apps.reporting.services.formatting import format_result
from apps.rules.models import MethodVersion
from tests.fixtures.hypothetical_rules import (
    build_limit,
    build_method,
    build_qualifier_policy,
)
from tests.fixtures.report_data import make_report_data

pytestmark = pytest.mark.django_db


def _method(**policy) -> MethodVersion:
    """An approved method with a low and a high report limit (synthetic values)."""
    method = build_method(
        method_code=f"QPF-{uuid.uuid4().hex[:8]}",
        status=MethodVersion.Status.DRAFT,
    )
    build_limit(method, element="Cu", limit_kind="low_report", value="0.01", unit="mg/L")
    build_limit(method, element="Cu", limit_kind="high_linear", value="5.00", unit="mg/L")
    if policy:
        build_qualifier_policy(method, **policy)
    method.status = MethodVersion.Status.APPROVED
    method.save()
    return method


def _format(value: str, method: MethodVersion) -> dict:
    return format_result(Decimal(value), method=method, element="Cu")


def test_below_the_limit_a_less_than_mark_is_written_and_the_value_kept():
    method = _method(under_limit_style="less_than_limit")

    display = _format("0.004", method)

    assert display["text"] == "<0.01"
    assert display["qualifier"] == "<"
    assert display["number"] is None
    assert display["value"] == "0.004"
    assert display["limit_status"] == "below"


def test_below_the_limit_without_a_policy_shows_the_raw_value_not_zero():
    method = _method()

    display = _format("0.004", method)

    assert display["text"] == "0.004"
    assert display["number"] == Decimal("0.004")
    assert display["qualifier"] == ""


def test_a_negative_value_is_never_turned_into_zero():
    method = _method()

    display = _format("-0.5", method)

    assert display["number"] == Decimal("-0.5")
    assert display["text"] == "-0.5"
    assert display["negative"] is True


def test_a_negative_value_with_the_report_raw_behavior_keeps_its_sign():
    method = _method(negative_behavior="report_raw")

    display = _format("-0.5", method)

    assert display["text"] == "-0.5"
    assert display["negative"] is True
    assert display["qualifier"] == ""


def test_a_negative_value_with_the_less_than_behavior_uses_the_limit_and_a_flag():
    method = _method(
        under_limit_style="less_than_limit", negative_behavior="less_than_limit"
    )

    display = _format("-0.5", method)

    assert display["text"] == "<0.01"
    assert display["negative"] is True


def test_a_zero_value_stays_zero_unless_the_policy_says_otherwise():
    method = _method(zero_behavior="report_raw")

    assert _format("0", method)["text"] == "0"

    with_limit = _method(zero_behavior="less_than_limit")

    assert _format("0", with_limit)["text"] == "<0.01"


def test_above_the_limit_without_permission_records_a_dilution_need():
    method = _method(over_limit_style="review_only")

    display = _format("5.5", method)

    assert display["qualifier"] == ""
    assert display["text"] == "5.5"
    assert display["needs_dilution"] is True
    assert display["limit_status"] == "above"


def test_above_the_limit_with_permission_writes_a_greater_than_mark():
    method = _method(over_limit_style="greater_than_limit")

    display = _format("5.5", method)

    assert display["text"] == ">5"
    assert display["qualifier"] == ">"


def test_the_customer_sheet_writes_the_less_than_mark_as_text():
    data = make_report_data(
        raw="0.004",
        low_report="0.01",
        qualifier={"under_limit_style": "less_than_limit"},
    )

    sheet = load_workbook(io.BytesIO(build_workbook(data.result_set))).active
    header = [cell.value for cell in sheet[1]]
    cell = sheet.cell(row=5, column=header.index("Cu") + 1)

    assert cell.value == "<0.01"
    assert data.version.value == Decimal("0.0040000000")


def test_the_internal_sheet_marks_the_dilution_need_without_a_greater_than_mark():
    data = make_report_data(
        raw="5.50",
        low_report="0.01",
        high_linear="5.00",
        qualifier={"over_limit_style": "review_only"},
    )

    sheet = load_workbook(
        io.BytesIO(
            build_workbook(data.result_set, kind=ReportVersion.Kind.INTERNAL)
        )
    ).active
    header = [cell.value for cell in sheet[4]]
    value_cell = sheet.cell(row=5, column=header.index("Cu") + 1)
    qc_cell = sheet.cell(row=5, column=header.index("QC") + 1)

    assert value_cell.value == 5.5
    assert qc_cell.value == "retest_or_dilution_required"
