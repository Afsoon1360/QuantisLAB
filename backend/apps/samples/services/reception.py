"""Atomic sample reception: one locked counter row per Jalali month (007 US1)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from django.db import transaction
from django.utils import timezone

from ..models import Case, Project, ReceptionCounter, Sample, SampleChangeEvent, SampleError
from .calendar import format_reception_number, jalali_month


@dataclass
class ReceptionPayload:
    project: Project
    origin: str
    actor: Any = None
    case: Case | None = None
    client_reference: str = ""
    bringer_name: str = ""
    bringer_org: str = ""
    bringer_phone: str = ""
    accepted_at: datetime | None = None
    extra: dict = field(default_factory=dict)


def _validate(payload: ReceptionPayload) -> None:
    if payload.origin not in Sample.Origin.values:
        raise SampleError("invalid_origin", "منشأ نمونه باید داخلی یا خارجی باشد.")
    if payload.origin == Sample.Origin.EXTERNAL and not payload.bringer_name.strip():
        raise SampleError(
            "bringer_required", "برای نمونهٔ خارجی نام آورنده اجباری است."
        )
    if payload.case is not None and payload.case.project_id != payload.project.pk:
        raise SampleError(
            "case_project_mismatch", "پروندهٔ انتخاب‌شده به همین پروژه تعلق ندارد."
        )


def _next_sequence(year: int, month: int) -> int:
    """Lock the month row, increment it, and return the new value inside the transaction."""
    counter, _ = ReceptionCounter.objects.get_or_create(
        year=year, month=month, defaults={"last_value": 0}
    )
    locked = ReceptionCounter.objects.select_for_update().get(pk=counter.pk)
    locked.last_value += 1
    locked.save(update_fields=["last_value", "updated_at"])
    return locked.last_value


def accept_sample(payload: ReceptionPayload) -> Sample:
    """Issue the next number for the sample's Jalali month and store the sample.

    The counter increment, the number and the sample row live in one transaction: a
    failure after the increment rolls the counter back, so no number is burned and no
    duplicate can be handed out.
    """
    _validate(payload)
    accepted_at = payload.accepted_at or timezone.now()
    year, month = jalali_month(accepted_at)
    with transaction.atomic():
        sequence = _next_sequence(year, month)
        number = format_reception_number(year, month, sequence)
        sample = Sample(
            reception_number=number,
            project=payload.project,
            case=payload.case,
            client_reference=payload.client_reference.strip(),
            origin=payload.origin,
            bringer_name=payload.bringer_name.strip(),
            bringer_org=payload.bringer_org.strip(),
            bringer_phone=payload.bringer_phone.strip(),
            accepted_at=accepted_at,
            jalali_year=year,
            jalali_month=month,
            created_by=payload.actor if getattr(payload.actor, "is_authenticated", False) else None,
        )
        sample.save()
        return sample


def change_origin(*, sample: Sample, origin: str, reason: str, actor: Any) -> Sample:
    """Changing origin is a recorded decision with a reason, not a silent edit."""
    reason = (reason or "").strip()
    if not reason:
        raise SampleError("reason_required", "دلیل تغییر منشأ اجباری است.")
    if origin not in Sample.Origin.values:
        raise SampleError("invalid_origin", "منشأ نمونه باید داخلی یا خارجی باشد.")
    if origin == sample.origin:
        raise SampleError("origin_unchanged", "منشأ نمونه تغییر نکرده است.")
    with transaction.atomic():
        previous = sample.origin
        sample.origin = origin
        sample.save(update_fields=["origin"])
        SampleChangeEvent.objects.create(
            sample=sample,
            action=SampleChangeEvent.Action.ORIGIN_CHANGED,
            reason=reason,
            detail={"from": previous, "to": origin},
            actor=actor if getattr(actor, "is_authenticated", False) else None,
        )
    return sample


def attach_case(*, sample: Sample, case: Case, reason: str, actor: Any) -> Sample:
    reason = (reason or "").strip()
    if not reason:
        raise SampleError("reason_required", "دلیل تغییر پرونده اجباری است.")
    if case.project_id != sample.project_id:
        raise SampleError(
            "case_project_mismatch", "پروندهٔ انتخاب‌شده به همین پروژه تعلق ندارد."
        )
    with transaction.atomic():
        previous = sample.case_id
        sample.case = case
        sample.save(update_fields=["case"])
        SampleChangeEvent.objects.create(
            sample=sample,
            action=SampleChangeEvent.Action.CASE_CHANGED,
            reason=reason,
            detail={"from": previous, "to": case.pk},
            actor=actor if getattr(actor, "is_authenticated", False) else None,
        )
    return sample


def monthly_list(year: int, month: int):
    return Sample.objects.filter(jalali_year=year, jalali_month=month)


__all__ = [
    "ReceptionPayload",
    "accept_sample",
    "attach_case",
    "change_origin",
    "monthly_list",
]
