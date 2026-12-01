"""Explicit row-kind decisions for one reading (002 FR-005, FR-006).

The kind is never derived from a sample name or prefix: it stays ``unknown`` until a
person sets it, and every change is appended to :class:`MappingEvent`.
"""
from __future__ import annotations

from typing import Any

from ..models import MappingEvent, RunReading
from ..parser.constants import KIND_LABELS, KIND_UNKNOWN, ROW_KINDS


class RowKindError(Exception):
    """Raised when a row-kind request cannot be honoured."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def set_row_kind(
    reading: RunReading,
    kind: str,
    *,
    actor: Any = None,
    reason: str = "",
) -> RunReading:
    """Set one reading's kind and append the decision event."""
    if kind not in ROW_KINDS:
        allowed = "، ".join(KIND_LABELS[value] for value in ROW_KINDS)
        raise RowKindError("invalid_kind", f"نوع ردیف نامعتبر است. مقادیر مجاز: {allowed}")

    previous = reading.kind or KIND_UNKNOWN
    if previous == kind:
        return reading

    reading.kind = kind
    reading.save(update_fields=["kind"])
    MappingEvent.objects.create(
        source_file=reading.source_file,
        reading=reading,
        target=MappingEvent.TARGET_ROW_KIND,
        previous_value=previous[:255],
        new_value=kind[:255],
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        reason=(reason or "")[:500],
    )
    return reading


__all__ = ["RowKindError", "set_row_kind"]
