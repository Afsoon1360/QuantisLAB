"""Synthetic dashboard fixtures: files in every queue state.

Nothing here is a laboratory file: names say ``synthetic`` and every value is invented.
"""
from __future__ import annotations

from apps.engine.models import QcEvaluation
from apps.engine.qc_kinds import QcKind
from apps.imports.models import Sample, SampleIdMapping, UploadedFile
from tests.fixtures.engine_data import accepted_qc, add_value, make_file


def failed_file(token: str) -> UploadedFile:
    """A file whose structural parse failed."""
    uploaded = make_file(
        name=f"synthetic-parse-failed-{token}.xlsx", sha=token.ljust(64, "0")
    )
    uploaded.parse_status = UploadedFile.ParseStatus.FAILED
    uploaded.save(update_fields=["parse_status"])
    return uploaded


def file_with_unmapped_id(token: str) -> UploadedFile:
    """A parsed file whose only raw identifier has no approved mapping."""
    uploaded = make_file(name=f"synthetic-unmapped-{token}.xlsx", sha=token.ljust(64, "1"))
    uploaded.parse_status = UploadedFile.ParseStatus.NEEDS_MAPPING
    uploaded.save(update_fields=["parse_status"])
    add_value(uploaded, raw="5.00", row=2, sample_id=f"RAW-{token[:4]}")
    return uploaded


def file_with_approved_mapping(token: str) -> UploadedFile:
    """A parsed file whose raw identifier was explicitly mapped and approved."""
    uploaded = make_file(name=f"synthetic-mapped-{token}.xlsx", sha=token.ljust(64, "2"))
    uploaded.parse_status = UploadedFile.ParseStatus.READY_FOR_QC
    uploaded.save(update_fields=["parse_status"])
    _reading, measured = add_value(uploaded, raw="7.50", row=2, sample_id=f"S-{token[:4]}")
    sample = Sample.objects.create(code=f"SYN-{token[:8]}")
    SampleIdMapping.objects.create(
        source_file=uploaded,
        raw_text=measured.reading.raw_sample_id,
        sample=sample,
        status=SampleIdMapping.Status.APPROVED,
    )
    return uploaded


def rejected_qc(source_file: UploadedFile, element: str = "Zn") -> QcEvaluation:
    """A stored rejected QC verdict (append-only, so it is written directly)."""
    return QcEvaluation.objects.create(
        source_file=source_file,
        element=element,
        qc_kind=QcKind.RECOVERY,
        qc_type="crm",
        status=QcEvaluation.Status.REJECTED,
        observed="7.00",
        reference="10.00",
        value="70",
        unit="mg/L",
        detail={"synthetic": True},
    )


__all__ = [
    "accepted_qc",
    "failed_file",
    "file_with_approved_mapping",
    "file_with_unmapped_id",
    "rejected_qc",
]
