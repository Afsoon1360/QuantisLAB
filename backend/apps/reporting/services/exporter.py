"""XLSX export in two profiles: customer (no internal QC) and internal review (006 US2)."""
from __future__ import annotations

import io
from decimal import Decimal

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from apps.engine.models import ResultValue
from apps.imports.models import SampleIdMapping
from apps.retest.services import provenance_for_file

from ..models import ExportTemplate, ReportVersion, ResultSet, ResultVersion
from ..templates_config import (
    CUSTOMER_COLUMNS,
    CUSTOMER_SHEET,
    INTERNAL_EXTRA_COLUMNS,
    INTERNAL_SHEET,
    REPORT_NOTE,
    default_element_order,
)
from .anonymize import anonymize_text
from .formatting import format_result


class ExportError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _template_order(template: ExportTemplate | None) -> list[str]:
    if template is not None and template.element_order:
        return list(template.element_order)
    return default_element_order()


def _approved_versions(result_set: ResultSet) -> list[ResultVersion]:
    """Newest approved version per result; older approved versions stay in history only."""
    rows = list(
        ResultVersion.objects.filter(
            result__source_file=result_set.source_file,
            status=ResultVersion.Status.APPROVED,
        )
        .select_related("result", "result__reading", "result__method_version")
        .order_by("result_id", "-version_no")
    )
    latest: dict[int, ResultVersion] = {}
    for version in rows:
        latest.setdefault(version.result_id, version)
    return sorted(
        latest.values(),
        key=lambda item: (item.result.reading.row_number, item.result.element),
    )


def _lab_no(source_file, raw_sample_id: str) -> str:
    mapping = (
        SampleIdMapping.objects.filter(
            source_file=source_file,
            raw_text=raw_sample_id,
            status=SampleIdMapping.Status.APPROVED,
        )
        .select_related("sample")
        .first()
    )
    return mapping.sample.code if mapping else ""


def _unit_for(versions: list[ResultVersion], element: str) -> str:
    for version in versions:
        if version.result.element == element and version.unit:
            return version.unit
    return ""


def build_workbook(
    result_set: ResultSet,
    *,
    kind: str = ReportVersion.Kind.CUSTOMER,
    template: ExportTemplate | None = None,
) -> bytes:
    """Return the XLSX bytes; a missing value stays an empty cell, never zero."""
    elements = _template_order(template)
    versions = _approved_versions(result_set)
    if not versions:
        raise ExportError(
            "no_approved_results",
            "هیچ نتیجهٔ تأییدشده‌ای برای این مجموعه وجود ندارد؛ گزارش رسمی ساخته نمی‌شود.",
        )
    internal = kind == ReportVersion.Kind.INTERNAL
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = INTERNAL_SHEET if internal else CUSTOMER_SHEET
    sheet.sheet_view.rightToLeft = True

    bold = Font(bold=True)
    sheet.cell(row=1, column=1, value="Element").font = bold
    sheet.cell(row=2, column=1, value="Unit").font = bold
    sheet.cell(row=3, column=1, value=REPORT_NOTE).font = bold
    header_offset = len(CUSTOMER_COLUMNS)
    for index, element in enumerate(elements):
        column = header_offset + index + 1
        sheet.cell(row=1, column=column, value=element).font = bold
        sheet.cell(row=2, column=column, value=_unit_for(versions, element))
    for index, label in enumerate(CUSTOMER_COLUMNS):
        sheet.cell(row=4, column=index + 1, value=label).font = bold
    for index, element in enumerate(elements):
        sheet.cell(row=4, column=header_offset + index + 1, value=element).font = bold
    if internal:
        for index, label in enumerate(INTERNAL_EXTRA_COLUMNS):
            sheet.cell(
                row=4, column=header_offset + len(elements) + index + 1, value=label
            ).font = bold

    by_reading: dict[int, list[ResultVersion]] = {}
    for version in versions:
        by_reading.setdefault(version.result.reading_id, []).append(version)

    # 016 FR-007: provenance is read once per file, not once per row.
    provenance = provenance_for_file(result_set.source_file) if internal else {}

    row = 5
    for sequence, rows in enumerate(by_reading.values(), start=1):
        reading = rows[0].result.reading
        raw_sample_id = reading.raw_sample_id
        sheet.cell(row=row, column=1, value=sequence)
        sheet.cell(row=row, column=2, value=raw_sample_id)
        sheet.cell(row=row, column=3, value=_lab_no(result_set.source_file, raw_sample_id))
        values = {item.result.element: item for item in rows}
        displays = {}
        for index, element in enumerate(elements):
            version = values.get(element)
            if version is not None:
                displays[element] = _display(version)
            cell = sheet.cell(
                row=row,
                column=header_offset + index + 1,
                value=_cell_value(version, displays.get(element)),
            )
            if version is not None and version.value is None:
                cell.value = None
        if internal:
            first = rows[0]
            base = header_offset + len(elements)
            sheet.cell(
                row=row,
                column=base + 1,
                value=anonymize_text(
                    first.result.qc_evaluation.status if first.result.qc_evaluation else "",
                    profile=kind,
                ),
            )
            sheet.cell(row=row, column=base + 2, value=first.result.execution_mode)
            sheet.cell(
                row=row,
                column=base + 3,
                value=f"v{first.result.method_version.version_number}",
            )
            sheet.cell(row=row, column=base + 4, value=first.result.measured_value.source_cell)
            own = displays.get(first.result.element, {})
            # A defined limit status and the uncertainty text of the element; an empty
            # text stays an empty cell, never zero (015 T019).
            sheet.cell(row=row, column=base + 5, value=own.get("limit_status", ""))
            sheet.cell(
                row=row, column=base + 6, value=own.get("uncertainty_text", "") or None
            )
            sources, dilutions = _retest_notes(provenance, raw_sample_id, rows)
            sheet.cell(row=row, column=base + 7, value=sources or None)
            sheet.cell(row=row, column=base + 8, value=dilutions or None)
            if own.get("needs_dilution"):
                sheet.cell(row=row, column=base + 1, value="retest_or_dilution_required")
        row += 1

    for index in range(1, header_offset + len(elements) + 1):
        sheet.column_dimensions[get_column_letter(index)].width = 14

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def _retest_notes(provenance: dict, raw_sample_id: str, rows: list[ResultVersion]):
    """Per-element reading source and dilution, empty when nothing was recorded."""
    sources: list[str] = []
    dilutions: list[str] = []
    for version in rows:
        element = version.result.element
        entry = provenance.get((raw_sample_id, element))
        if not entry:
            continue
        if entry.get("selected_reading_id"):
            sources.append(f"{element}: row {entry['selected_row']}")
        if entry.get("dilution_factor"):
            factor = Decimal(entry["dilution_factor"]).normalize()
            dilutions.append(f"{element}: x{format(factor, 'f')} {entry['dilution_unit']}".strip())
    return "; ".join(sources), "; ".join(dilutions)


def _display(version: ResultVersion) -> dict:
    """Display form of a reported value; see ``services.formatting`` (015)."""
    return format_result(
        version.value,
        method=version.result.method_version,
        element=version.result.element,
    )


def _cell_value(version: ResultVersion | None, display: dict | None = None):
    """A ``<``/``>`` mark stays text; a plain value stays a number, never a string."""
    if version is None:
        return None
    display = display or _display(version)
    if display["qualifier"]:
        return display["text"]
    return _decimal_or_none(display["number"])


def _decimal_or_none(value: Decimal | None):
    return None if value is None else float(value)


def exportable_results(result_set: ResultSet) -> list[ResultValue]:
    return [version.result for version in _approved_versions(result_set)]


__all__ = ["ExportError", "build_workbook", "exportable_results"]
