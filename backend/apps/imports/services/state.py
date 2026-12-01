"""Recorded status transitions of an imported raw file (FR-011).

Every transition is append-only: the new status is written on the file itself and an
:class:`AuditEvent` keeps who changed it, when, and why. Nothing here evaluates QC or
touches a measured value.
"""
from __future__ import annotations

from typing import Any

from ..models import AuditEvent, UploadedFile


def record_status_change(
    uploaded_file: UploadedFile,
    *,
    from_status: str,
    to_status: str,
    actor: Any = None,
    reason: str = "",
    **details: Any,
) -> AuditEvent:
    """Append one status transition; never creates a second, silent state change."""
    return AuditEvent.objects.create(
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        action=AuditEvent.Action.STATUS_CHANGED,
        source_file=uploaded_file,
        file_sha256=uploaded_file.sha256,
        details={
            "from_status": from_status,
            "to_status": to_status,
            "reason": reason,
            **details,
        },
    )


__all__ = ["record_status_change"]
