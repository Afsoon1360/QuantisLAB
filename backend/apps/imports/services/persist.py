"""Persist a structural parse result atomically.

A failed parse must not leave half a file's readings in the database: everything is
written inside one transaction (spec v2.1 §6.2).
"""
from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from ..models import MeasuredValue, ParseIssue, RunReading, UploadedFile
from ..parser.readings import ParseResult


@transaction.atomic
def persist_parse_result(uploaded_file: UploadedFile, result: ParseResult) -> None:
    readings: list[RunReading] = []
    for parsed in result.readings:
        readings.append(
            RunReading(
                source_file=uploaded_file,
                sheet=parsed.sheet,
                row_number=parsed.row_number,
                sequence_no=parsed.sequence_no,
                raw_sample_id=parsed.raw_sample_id,
                read_at_text=parsed.read_at_text,
                device_fields=parsed.device_fields,
            )
        )
    created = RunReading.objects.bulk_create(readings)

    values: list[MeasuredValue] = []
    for reading, parsed in zip(created, result.readings, strict=True):
        for value in parsed.values:
            values.append(
                MeasuredValue(
                    reading=reading,
                    element=value.element,
                    wavelength_nm=value.wavelength_nm,
                    unit=value.unit or "",
                    active_header=value.active_header,
                    raw_text=value.raw_text[:255],
                    numeric_value=value.numeric_value,
                    value_state=value.value_state,
                    source_sheet=value.source_sheet,
                    source_row=value.source_row,
                    source_column=value.source_column,
                    source_cell=value.source_cell,
                )
            )
    MeasuredValue.objects.bulk_create(values)

    ParseIssue.objects.bulk_create(
        [
            ParseIssue(
                source_file=uploaded_file,
                severity=issue.severity,
                code=issue.code,
                sheet=issue.sheet,
                cell=issue.cell,
                message=issue.message,
            )
            for issue in result.issues
        ]
    )

    # A file whose rows carry raw sample ids cannot be evaluated before every id is
    # mapped to an approved sample (002 FR-003); it stays in NEEDS_MAPPING.
    has_identifiers = any(parsed.raw_sample_id for parsed in result.readings)
    uploaded_file.parse_status = (
        UploadedFile.ParseStatus.NEEDS_MAPPING
        if has_identifiers
        else UploadedFile.ParseStatus.PARSED
    )
    uploaded_file.parse_finished_at = timezone.now()
    # Keep the sheet report with the file so the preview can show which of the nine
    # expected sheets were present, empty or missing. This is structure, not a result.
    uploaded_file.sheet_summary = [
        {
            "name": sheet.name,
            "present": sheet.present,
            "status": sheet.status,
            "row_count": sheet.row_count,
        }
        for sheet in result.sheets
    ]
    uploaded_file.save(
        update_fields=["parse_status", "parse_finished_at", "sheet_summary"]
    )


def mark_parse_failed(uploaded_file: UploadedFile, message: str) -> None:
    uploaded_file.parse_status = UploadedFile.ParseStatus.FAILED
    uploaded_file.parse_finished_at = timezone.now()
    uploaded_file.save(update_fields=["parse_status", "parse_finished_at"])
    ParseIssue.objects.create(
        source_file=uploaded_file,
        severity="error",
        code="parse_failed",
        message=message[:500],
    )
