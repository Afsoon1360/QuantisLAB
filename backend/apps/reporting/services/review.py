"""Review services: a change always needs a reason and creates a new version (006 US1)."""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.db import transaction
from django.utils import timezone

from apps.accounts.roles import CAPABILITY_RESULTS_APPROVE, has_capability
from apps.engine.models import ResultValue

from ..models import ResultVersion


class ReviewError(Exception):
    """A refused review operation with a stable code."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _next_version_no(result: ResultValue) -> int:
    latest = result.versions.order_by("-version_no").first()
    return 1 if latest is None else latest.version_no + 1


def create_result_version(
    *,
    result: ResultValue,
    actor: Any,
    value: Decimal | None = None,
    unit: str | None = None,
    reason: str = "",
) -> ResultVersion:
    """Append a reviewed version; an empty reason is refused (A19)."""
    reason = (reason or "").strip()
    if not reason:
        raise ReviewError("reason_required", "دلیل تغییر نتیجه اجباری است.")
    latest = result.versions.order_by("-version_no").first()
    if value is None:
        value = latest.value if latest else result.official_value
    unit = (unit if unit is not None else (latest.unit if latest else result.unit)) or ""
    with transaction.atomic():
        return ResultVersion.objects.create(
            result=result,
            version_no=_next_version_no(result),
            value=value,
            unit=unit,
            status=ResultVersion.Status.DRAFT,
            reason=reason,
            actor=actor if getattr(actor, "is_authenticated", False) else None,
            supersedes=latest,
        )


def approve_result_version(version: ResultVersion, actor: Any) -> ResultVersion:
    """Approve a draft version; only the scientific role may do it (A34 base)."""
    if not has_capability(actor, CAPABILITY_RESULTS_APPROVE):
        raise ReviewError("forbidden", "تأیید نتیجه به نقش مسئول فنی نیاز دارد.")
    if version.status == ResultVersion.Status.APPROVED:
        return version
    version.status = ResultVersion.Status.APPROVED
    version.approved_by = actor
    version.approved_at = timezone.now()
    version.save(update_fields=["status", "approved_by", "approved_at"])
    return version


def approved_value_for(result: ResultValue) -> Decimal | None:
    """The value a report must carry: the approved version, never a draft."""
    version = result.versions.filter(status=ResultVersion.Status.APPROVED).order_by(
        "-version_no"
    ).first()
    if version is not None:
        return version.value
    return None


def history(result: ResultValue) -> list[dict]:
    return [
        {
            "version_no": version.version_no,
            "value": str(version.value) if version.value is not None else None,
            "unit": version.unit,
            "status": version.status,
            "reason": version.reason,
            "actor": version.actor_id,
            "created_at": version.created_at.isoformat(),
        }
        for version in result.versions.order_by("version_no")
    ]


__all__ = [
    "ReviewError",
    "approve_result_version",
    "approved_value_for",
    "create_result_version",
    "history",
]
