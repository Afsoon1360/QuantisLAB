"""Synthetic raw data for engine tests.

Every value here is invented and labelled: no laboratory file is involved.
"""
from __future__ import annotations

from decimal import Decimal

from apps.imports.models import MeasuredValue, RunReading, UploadedFile
from apps.imports.parser.constants import KIND_SAMPLE


def make_file(*, actor=None, name: str = "synthetic-engine.xlsx", sha: str = "a" * 64) -> UploadedFile:
    return UploadedFile.objects.create(
        original_filename=name,
        sha256=sha,
        storage_path=f"/tmp/{name}",
        size_bytes=1024,
        uploaded_by=actor,
    )


def add_value(
    source_file: UploadedFile,
    *,
    element: str = "Cu",
    raw: str = "9.80",
    unit: str = "mg/L",
    kind: str = KIND_SAMPLE,
    row: int = 2,
    sheet: str = "Conc. in Sample Units",
    wavelength: str = "324.754",
    sample_id: str = "s1",
) -> tuple[RunReading, MeasuredValue]:
    reading = RunReading.objects.create(
        source_file=source_file,
        sheet=sheet,
        row_number=row,
        sequence_no=row,
        raw_sample_id=sample_id,
        kind=kind,
    )
    measured = MeasuredValue.objects.create(
        reading=reading,
        element=element,
        wavelength_nm=Decimal(wavelength) if wavelength else None,
        unit=unit,
        active_header=f"{element} {wavelength} ({unit})",
        raw_text=str(raw),
        numeric_value=Decimal(str(raw)),
        value_state="numeric",
        source_sheet=sheet,
        source_row=row,
        source_column=3,
        source_cell=f"C{row}",
    )
    return reading, measured


def accepted_qc(source_file, *, element: str = "Cu", observed: str = "9.60", reference: str = "10.00"):
    """Store an accepted CRM QC verdict without going through the API."""
    from apps.engine.models import QcEvaluation
    from apps.engine.qc_kinds import QcKind

    return QcEvaluation.objects.create(
        source_file=source_file,
        element=element,
        qc_kind=QcKind.RECOVERY,
        qc_type="crm",
        observed=Decimal(observed),
        reference=Decimal(reference),
        value=Decimal(96),
        unit="mg/L",
        status=QcEvaluation.Status.ACCEPTED,
        detail={"synthetic": True},
    )
