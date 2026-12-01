"""Append-only audit trail for raw file access.

Every upload and every preview read leaves one immutable row (spec 000 FR-007).
There is no update or delete helper on purpose; corrections are new rows.
"""
from __future__ import annotations

from django.contrib.auth.models import AbstractBaseUser

from ..models import AuditEvent, UploadedFile


def record_audit(
    *,
    actor: AbstractBaseUser | None,
    action: str,
    uploaded_file: UploadedFile | None = None,
    **details: object,
) -> AuditEvent:
    """Store one audit row; never mutates an existing event."""
    return AuditEvent.objects.create(
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        action=action,
        source_file=uploaded_file,
        file_sha256=getattr(uploaded_file, "sha256", "") or "",
        details=dict(details),
    )
