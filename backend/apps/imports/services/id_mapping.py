"""Explicit mapping of raw instrument identifiers to laboratory samples.

Rules (002 FR-002, FR-003, FR-004, FR-008):
* a mapping starts as ``draft``; only :func:`approve_mapping` makes it ``approved``;
* no similarity score, prefix reading or fuzzy match exists anywhere in this module —
  the raw text is compared exactly, and a missing mapping stays missing;
* re-pointing an approved mapping resets it to draft;
* every change is appended to :class:`MappingEvent`, and the file only leaves
  ``NEEDS_MAPPING`` when every identifier is approved and no conflict remains.
"""
from __future__ import annotations

from typing import Any

from django.db.models import Count
from django.utils import timezone

from ..models import MappingEvent, RunReading, Sample, SampleIdMapping, UploadedFile
from .state import record_status_change

MAX_IDENTIFIERS = 1000


class MappingError(Exception):
    """Raised when a mapping request cannot be honoured."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _snapshot(mapping: SampleIdMapping) -> str:
    return f"{mapping.status}:{mapping.sample.code}"


def _record_event(
    mapping: SampleIdMapping,
    *,
    previous: str,
    new: str,
    actor: Any,
    reason: str,
) -> MappingEvent:
    return MappingEvent.objects.create(
        source_file=mapping.source_file,
        mapping=mapping,
        target=MappingEvent.TARGET_MAPPING,
        previous_value=previous[:255],
        new_value=new[:255],
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        reason=reason[:500],
    )


def identifiers_for_file(uploaded_file: UploadedFile) -> list[dict]:
    """List every distinct raw identifier with its reading count, sheets and mapping."""
    rows = (
        RunReading.objects.filter(source_file=uploaded_file)
        .exclude(raw_sample_id="")
        .values("raw_sample_id", "sheet")
        .annotate(total=Count("id"))
        .order_by("raw_sample_id")
    )

    per_identifier: dict[str, dict] = {}
    for row in rows:
        entry = per_identifier.setdefault(
            row["raw_sample_id"], {"raw_text": row["raw_sample_id"], "reading_count": 0, "sheets": []}
        )
        entry["reading_count"] += row["total"]
        if row["sheet"] not in entry["sheets"]:
            entry["sheets"].append(row["sheet"])

    mappings = {
        mapping.raw_text: mapping
        for mapping in SampleIdMapping.objects.filter(source_file=uploaded_file).select_related(
            "sample", "approved_by"
        )
    }
    conflicts = conflicts_for_file(uploaded_file)

    identifiers = []
    for raw_text in sorted(per_identifier)[:MAX_IDENTIFIERS]:
        entry = per_identifier[raw_text]
        mapping = mappings.get(raw_text)
        entry["mapping"] = (
            {
                "id": mapping.id,
                "status": mapping.status,
                "sample_code": mapping.sample.code,
                "reason": mapping.reason,
                "approved_at": mapping.approved_at,
            }
            if mapping
            else None
        )
        entry["conflict_sample_codes"] = conflicts.get(raw_text, [])
        identifiers.append(entry)
    return identifiers


def conflicts_for_file(uploaded_file: UploadedFile) -> dict[str, list[str]]:
    """Approved mappings of other files that point the same raw id at another sample."""
    approved = SampleIdMapping.objects.filter(
        source_file=uploaded_file, status=SampleIdMapping.Status.APPROVED
    ).select_related("sample")

    conflicts: dict[str, list[str]] = {}
    for mapping in approved:
        others = (
            SampleIdMapping.objects.filter(
                raw_text=mapping.raw_text,
                status=SampleIdMapping.Status.APPROVED,
            )
            .exclude(source_file=uploaded_file)
            .exclude(sample=mapping.sample)
            .select_related("sample")
        )
        codes = sorted({other.sample.code for other in others})
        if codes:
            conflicts[mapping.raw_text] = codes
    return conflicts


def unmapped_identifiers(uploaded_file: UploadedFile) -> list[str]:
    """Raw identifiers without an approved mapping (conflicts count as unmapped)."""
    conflicts = conflicts_for_file(uploaded_file)
    return [
        entry["raw_text"]
        for entry in identifiers_for_file(uploaded_file)
        if entry["mapping"] is None
        or entry["mapping"]["status"] != SampleIdMapping.Status.APPROVED
        or entry["raw_text"] in conflicts
    ]


def is_ready_for_qc(uploaded_file: UploadedFile) -> bool:
    """The file may only enter QC evaluation when nothing is unmapped or conflicted."""
    return not unmapped_identifiers(uploaded_file)


def refresh_file_status(uploaded_file: UploadedFile, *, actor: Any = None) -> str:
    """Move the file between NEEDS_MAPPING and READY_FOR_QC, recording the transition."""
    previous = uploaded_file.parse_status
    if not RunReading.objects.filter(source_file=uploaded_file).exists():
        return previous

    target = (
        UploadedFile.ParseStatus.READY_FOR_QC
        if is_ready_for_qc(uploaded_file)
        else UploadedFile.ParseStatus.NEEDS_MAPPING
    )
    if previous == target:
        return previous

    uploaded_file.parse_status = target
    uploaded_file.save(update_fields=["parse_status"])
    record_status_change(
        uploaded_file,
        from_status=previous,
        to_status=target,
        actor=actor,
        reason="mapping_status_refreshed",
        unmapped=len(unmapped_identifiers(uploaded_file)),
    )
    return target


def get_or_create_mapping(
    uploaded_file: UploadedFile,
    *,
    raw_text: str,
    sample: Sample,
    actor: Any = None,
    reason: str = "",
) -> SampleIdMapping:
    """Create a draft mapping, or re-point an existing one back to draft."""
    raw_text = (raw_text or "").strip()
    if not raw_text:
        raise MappingError("invalid_raw_text", "شناسهٔ خام نمی‌تواند خالی باشد.")

    mapping = SampleIdMapping.objects.filter(
        source_file=uploaded_file, raw_text=raw_text
    ).first()

    if mapping is None:
        mapping = SampleIdMapping.objects.create(
            source_file=uploaded_file,
            raw_text=raw_text,
            sample=sample,
            status=SampleIdMapping.Status.DRAFT,
            reason=(reason or "")[:500],
            created_by=actor if getattr(actor, "is_authenticated", False) else None,
        )
        _record_event(mapping, previous="", new=_snapshot(mapping), actor=actor, reason=reason)
    else:
        previous = _snapshot(mapping)
        mapping.sample = sample
        mapping.reason = (reason or "")[:500]
        mapping.status = SampleIdMapping.Status.DRAFT
        mapping.approved_by = None
        mapping.approved_at = None
        mapping.save(update_fields=["sample", "reason", "status", "approved_by", "approved_at", "updated_at"])
        _record_event(mapping, previous=previous, new=_snapshot(mapping), actor=actor, reason=reason)

    refresh_file_status(uploaded_file, actor=actor)
    return mapping


def approve_mapping(
    mapping: SampleIdMapping, *, actor: Any = None, reason: str = ""
) -> SampleIdMapping:
    """Approve a draft mapping. Re-approving an approved mapping is a no-op."""
    if mapping.status == SampleIdMapping.Status.APPROVED:
        return mapping

    previous = _snapshot(mapping)
    mapping.status = SampleIdMapping.Status.APPROVED
    mapping.approved_by = actor if getattr(actor, "is_authenticated", False) else None
    mapping.approved_at = timezone.now()
    if reason:
        mapping.reason = reason[:500]
    mapping.save(update_fields=["status", "approved_by", "approved_at", "reason", "updated_at"])
    _record_event(mapping, previous=previous, new=_snapshot(mapping), actor=actor, reason=reason)

    refresh_file_status(mapping.source_file, actor=actor)
    return mapping


__all__ = [
    "MAX_IDENTIFIERS",
    "MappingError",
    "approve_mapping",
    "conflicts_for_file",
    "get_or_create_mapping",
    "identifiers_for_file",
    "is_ready_for_qc",
    "refresh_file_status",
    "unmapped_identifiers",
]
