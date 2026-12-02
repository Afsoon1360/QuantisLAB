"""A14 — XLSX layout: template element order, units, blank for missing, two profiles."""
from __future__ import annotations

import io

import pytest
from openpyxl import load_workbook

from apps.reporting.models import ExportTemplate, ReportVersion
from apps.reporting.services import build_workbook
from apps.reporting.templates_config import ELEMENT_ORDER
from tests.fixtures.report_data import make_report_data

pytestmark = pytest.mark.django_db


def _sheet(result_set, kind=ReportVersion.Kind.CUSTOMER, template=None):
    data = build_workbook(result_set, kind=kind, template=template)
    return load_workbook(io.BytesIO(data)).active


def test_customer_sheet_follows_the_template_order_and_units():
    data = make_report_data(element="Cu", raw="9.80", unit="mg/L")

    sheet = _sheet(data.result_set)

    header = [cell.value for cell in sheet[1]][3:]
    assert header == list(ELEMENT_ORDER)
    copper = list(ELEMENT_ORDER).index("Cu") + 4
    assert sheet.cell(row=2, column=copper).value == "mg/L"
    zinc = list(ELEMENT_ORDER).index("Zn") + 4
    assert sheet.cell(row=2, column=zinc).value in (None, "")
    assert sheet.cell(row=4, column=2).value == "Sample NO."
    assert sheet.cell(row=4, column=3).value == "Lab. NO."


def test_value_cell_matches_the_approved_version():
    data = make_report_data(element="Cu", raw="9.80")

    sheet = _sheet(data.result_set)

    column = list(ELEMENT_ORDER).index("Cu") + 4
    assert float(sheet.cell(row=5, column=column).value) == 9.8
    assert sheet.cell(row=5, column=2).value == "s1"


def test_missing_element_stays_blank_and_never_zero():
    data = make_report_data(element="Cu", raw="9.80")

    sheet = _sheet(data.result_set)

    column = list(ELEMENT_ORDER).index("Zn") + 4
    assert sheet.cell(row=5, column=column).value in (None, "")


def test_internal_profile_adds_qc_columns_and_customer_does_not():
    data = make_report_data()

    customer = _sheet(data.result_set)
    internal = _sheet(data.result_set, kind=ReportVersion.Kind.INTERNAL)

    last_customer = len(ELEMENT_ORDER) + 3
    assert customer.cell(row=4, column=last_customer + 1).value is None
    assert internal.cell(row=4, column=last_customer + 1).value == "QC"
    assert internal.cell(row=4, column=last_customer + 4).value == "Source cell"


def test_a_template_version_controls_the_column_order():
    data = make_report_data()
    template = ExportTemplate.objects.create(
        name="lab-order", version=1, element_order=["Zn", "Cu", "Fe"]
    )

    sheet = _sheet(data.result_set, template=template)

    assert [cell.value for cell in sheet[1]][3:6] == ["Zn", "Cu", "Fe"]
