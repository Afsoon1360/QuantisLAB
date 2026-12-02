"""A missing value is an empty cell; zero is a measurement, blank is not (006 T021)."""
from __future__ import annotations

import io

import pytest
from openpyxl import load_workbook

from apps.reporting.models import ResultVersion
from apps.reporting.services import build_workbook
from apps.reporting.templates_config import ELEMENT_ORDER
from tests.fixtures.report_data import make_report_data

pytestmark = pytest.mark.django_db


def test_absent_element_and_null_value_stay_blank():
    data = make_report_data(element="Cu", raw="9.80")

    sheet = load_workbook(io.BytesIO(build_workbook(data.result_set))).active
    copper = list(ELEMENT_ORDER).index("Cu") + 4
    zinc = list(ELEMENT_ORDER).index("Zn") + 4

    assert float(sheet.cell(row=5, column=copper).value) == 9.8
    assert sheet.cell(row=5, column=zinc).value is None


def test_an_approved_version_without_value_is_not_exported_as_zero():
    data = make_report_data()
    ResultVersion.objects.create(
        result=data.result,
        version_no=2,
        value=None,
        unit="mg/L",
        status=ResultVersion.Status.APPROVED,
        reason="تأیید بدون مقدار عددی (آزمایشی)",
    )

    sheet = load_workbook(io.BytesIO(build_workbook(data.result_set))).active
    copper = list(ELEMENT_ORDER).index("Cu") + 4
    cell = sheet.cell(row=5, column=copper)

    assert cell.value is None
    assert cell.value != 0
