"""Instrument sample list, template versions and printable labels (018).

Nothing here writes a laboratory value: the list only repeats the acceptance code and
the identifiers a person typed at reception. Rules enforced here:

* the column set comes from an approved template version, or from the general
  template; a general output always carries a plain warning in the file itself
  (FR-002, SC-002);
* an approved template never changes; a different column set is a new draft version
  that only the scientific role may approve (FR-003, SC-003);
* a voided sample is left out by default and the count is written in the export
  record, never dropped silently (FR-006);
* every issued file gets an append-only ``DeviceListExport`` with actor, time and
  SHA-256 (FR-007);
* the label QR is built locally with ``segno``; no network call is made (FR-008).
"""
from __future__ import annotations

import csv
import hashlib
import io
from dataclasses import dataclass
from typing import Any, Iterable

from django.db import transaction
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter
from segno import make as make_qr

from ..models import DeviceListExport, DeviceListTemplate, Sample, SampleError

WARNING_TEXT = (
    "قالب عمومی — نیازمند آزمون دستگاه (GENERAL TEMPLATE — NOT TESTED ON DEVICE)"
)
GENERAL_CODE = "general"

#: The only fields an instrument list may carry; the order is the template's.
FIELD_LABELS: dict[str, str] = {
    "acceptance_code": "Acceptance code",
    "lab_no": "Lab. NO.",
    "sample_type": "Sample type",
    "requested_elements": "Requested elements",
    "project_code": "Project",
    "case_code": "Case",
    "origin": "Origin",
    "status": "Status",
}

DEFAULT_COLUMNS: tuple[str, ...] = (
    "acceptance_code",
    "lab_no",
    "sample_type",
    "requested_elements",
)


class DeviceListError(SampleError):
    """A refused device-list operation with a stable code."""


@dataclass
class DeviceListFile:
    content: bytes
    filename: str
    row_count: int
    excluded_voided: int
    sha256: str
    template_version: int | None
    warning: str


def validate_columns(columns: Iterable[str]) -> list[str]:
    ordered: list[str] = []
    for raw in columns:
        name = str(raw).strip()
        if not name:
            continue
        if name not in FIELD_LABELS:
            raise DeviceListError(
                "unknown_column", f"ستون «{name}» در فهرست مجاز قالب نیست."
            )
        if name in ordered:
            raise DeviceListError(
                "duplicate_column", f"ستون «{name}» دوباره تکرار شده است."
            )
        ordered.append(name)
    if not ordered:
        raise DeviceListError("empty_columns", "قالب بدون ستون ساخته نمی‌شود.")
    return ordered


def active_template() -> DeviceListTemplate | None:
    """The newest approved version, or ``None`` while only the general output exists."""
    return (
        DeviceListTemplate.objects.filter(status=DeviceListTemplate.Status.APPROVED)
        .order_by("-version_number", "-id")
        .first()
    )


def create_template_version(
    *, actor: Any, columns: Iterable[str], note: str = ""
) -> DeviceListTemplate:
    """A new draft version; the approved one stays as it is (FR-003)."""
    ordered = validate_columns(columns)
    with transaction.atomic():
        last = (
            DeviceListTemplate.objects.filter(code=GENERAL_CODE)
            .order_by("-version_number")
            .first()
        )
        number = 1 if last is None else last.version_number + 1
        return DeviceListTemplate.objects.create(
            code=GENERAL_CODE,
            version_number=number,
            columns=ordered,
            status=DeviceListTemplate.Status.DRAFT,
            is_general=True,
            note=(note or "").strip(),
            created_by=actor if getattr(actor, "is_authenticated", False) else None,
        )


def approve_template(*, template: DeviceListTemplate, actor: Any) -> DeviceListTemplate:
    if template.status != DeviceListTemplate.Status.DRAFT:
        raise DeviceListError(
            "template_not_draft", "فقط نسخهٔ پیش‌نویس قالب تأیید می‌شود."
        )
    with transaction.atomic():
        previous = DeviceListTemplate.objects.filter(
            code=template.code, status=DeviceListTemplate.Status.APPROVED
        ).exclude(pk=template.pk)
        for row in previous:
            row.status = DeviceListTemplate.Status.RETIRED
            row.retired_at = timezone.now()
            row.save(update_fields=["status", "retired_at"])
        template.status = DeviceListTemplate.Status.APPROVED
        template.approved_by = actor if getattr(actor, "is_authenticated", False) else None
        template.approved_at = timezone.now()
        template.save(update_fields=["status", "approved_by", "approved_at"])
    return template


def columns_for(template: DeviceListTemplate | None) -> list[str]:
    if template is None:
        return list(DEFAULT_COLUMNS)
    return validate_columns(template.columns)


def _test_notes(sample: Sample) -> tuple[str, str]:
    rows = list(
        sample.test_requests.select_related("test_type").exclude(
            status="cancelled"
        )[:50]
    )
    types: list[str] = []
    elements: list[str] = []
    for row in rows:
        code = row.test_type.code
        if code and code not in types:
            types.append(code)
        for element in row.requested_elements or []:
            if element not in elements:
                elements.append(element)
    return "; ".join(types), "; ".join(elements)


def row_for(sample: Sample, columns: Iterable[str]) -> dict[str, str]:
    sample_types, elements = _test_notes(sample)
    values = {
        "acceptance_code": sample.reception_number,
        "lab_no": sample.client_reference,
        "sample_type": sample_types,
        "requested_elements": elements,
        "project_code": sample.project.code,
        "case_code": sample.case.code if sample.case_id else "",
        "origin": sample.origin,
        "status": sample.status,
    }
    return {name: values.get(name, "") for name in columns}


def select_samples(*, month: str = "", status: str = "", limit: int = 5000):
    queryset = Sample.objects.select_related("project", "case").order_by(
        "accepted_at", "id"
    )
    if month and len(month) == 7 and "-" in month:
        year, month_value = month.split("-", 1)
        if year.isdigit() and month_value.isdigit():
            queryset = queryset.filter(
                jalali_year=int(year), jalali_month=int(month_value)
            )
    if status in Sample.Status.values:
        queryset = queryset.filter(status=status)
    return list(queryset[:limit])


def _csv_bytes(columns: list[str], rows: list[dict[str, str]], warning: str) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow([f"# {warning}"])
    writer.writerow([FIELD_LABELS[name] for name in columns])
    for row in rows:
        writer.writerow([row.get(name, "") for name in columns])
    # A BOM keeps Persian text readable when the sheet is opened in Excel.
    return buffer.getvalue().encode("utf-8-sig")


def _xlsx_bytes(columns: list[str], rows: list[dict[str, str]], warning: str) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "device-list"
    sheet.sheet_view.rightToLeft = True
    bold = Font(bold=True)
    sheet.cell(row=1, column=1, value=warning).font = bold
    for index, name in enumerate(columns, start=1):
        sheet.cell(row=3, column=index, value=FIELD_LABELS[name]).font = bold
    for offset, row in enumerate(rows, start=4):
        for index, name in enumerate(columns, start=1):
            sheet.cell(row=offset, column=index, value=row.get(name, ""))
    for index in range(1, len(columns) + 1):
        sheet.column_dimensions[get_column_letter(index)].width = 20
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def build_device_list(
    *,
    actor: Any,
    export_format: str,
    month: str = "",
    status: str = "",
    include_voided: bool = False,
    template: DeviceListTemplate | None = None,
    record: bool = True,
) -> DeviceListFile:
    """Build the file, write the export record, and return the bytes and counts."""
    if export_format not in DeviceListExport.Format.values:
        raise DeviceListError("unknown_format", "قالب فایل باید CSV یا XLSX باشد.")
    resolved = template if template is not None else active_template()
    columns = columns_for(resolved)
    warning = WARNING_TEXT
    samples = select_samples(month=month, status=status)
    voided = [row for row in samples if row.status == Sample.Status.VOIDED]
    selected = samples if include_voided else [
        row for row in samples if row.status != Sample.Status.VOIDED
    ]
    rows = [row_for(row, columns) for row in selected]
    content = (
        _csv_bytes(columns, rows, warning)
        if export_format == DeviceListExport.Format.CSV
        else _xlsx_bytes(columns, rows, warning)
    )
    digest = hashlib.sha256(content).hexdigest()
    stamp = timezone.now().strftime("%Y%m%d-%H%M%S")
    filename = f"device-list-{stamp}.{export_format}"
    result = DeviceListFile(
        content=content,
        filename=filename,
        row_count=len(rows),
        excluded_voided=0 if include_voided else len(voided),
        sha256=digest,
        template_version=resolved.version_number if resolved is not None else None,
        warning=warning,
    )
    if record:
        DeviceListExport.objects.create(
            template=resolved,
            export_format=export_format,
            filters={"month": month, "status": status, "include_voided": include_voided},
            row_count=result.row_count,
            excluded_voided=result.excluded_voided,
            file_sha256=digest,
            file_name=filename,
            export_label=warning,
            created_by=actor if getattr(actor, "is_authenticated", False) else None,
        )
    return result


def label_svg(*, sample: Sample, include_warning: bool = True) -> str:
    """A printable label: a locally generated QR plus the readable code (FR-005)."""
    qr_uri = make_qr(sample.reception_number, error="m").svg_data_uri(scale=4, border=2)
    lines = [
        sample.reception_number,
        f"{sample.project.code} · {sample.jalali_year:04d}-{sample.jalali_month:02d}",
    ]
    if sample.client_reference:
        lines.append(sample.client_reference)
    warning = WARNING_TEXT if include_warning else ""
    text_rows = "".join(
        (
            f'<text x="160" y="{58 + index * 22}" text-anchor="middle" '
            'font-family="Vazirmatn, Tahoma, sans-serif" font-size="16" '
            f'direction="rtl">{_escape(line)}</text>'
        )
        for index, line in enumerate(lines)
    )
    warning_row = (
        f'<text x="160" y="398" text-anchor="middle" '
        'font-family="Vazirmatn, Tahoma, sans-serif" font-size="9" fill="#b45309" '
        f'direction="rtl">{_escape(warning)}</text>'
        if warning
        else ""
    )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="320" height="420" '
        'viewBox="0 0 320 420">'
        '<rect width="320" height="420" fill="#ffffff"/>'
        f"{text_rows}"
        f'<image x="40" y="120" width="240" height="240" href="{qr_uri}"/>'
        f"{warning_row}"
        "</svg>"
    )


def _escape(value: str) -> str:
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


__all__ = [
    "DEFAULT_COLUMNS",
    "DeviceListError",
    "DeviceListFile",
    "FIELD_LABELS",
    "GENERAL_CODE",
    "WARNING_TEXT",
    "active_template",
    "approve_template",
    "build_device_list",
    "columns_for",
    "create_template_version",
    "label_svg",
    "row_for",
    "select_samples",
    "validate_columns",
]
