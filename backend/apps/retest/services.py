"""Retest cycle services (016).

Every refusal is a :class:`RetestError` with a stable code. Nothing here computes a
concentration, a factor or a final value: the services record what a person did and
refuse an incomplete record.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import SecurityEvent
from apps.accounts.roles import (
    CAPABILITY_IMPORT_UPLOAD,
    CAPABILITY_RESULTS_APPROVE,
    has_capability,
)
from apps.accounts.services import record_security_event
from apps.imports.models import RunReading, SampleIdMapping
from apps.rules.models import MethodVersion, RuleApprovalEvent
from apps.rules.services import _version_event

from .models import (
    DilutionEvent,
    ReadingSelection,
    RetestCycle,
    RetestError,
    RetestReading,
    RetestRequest,
)

RECORD_CAPABILITY = CAPABILITY_IMPORT_UPLOAD
#: Selecting the valid reading is a scientific decision, not data entry (FR-004).
DECIDE_CAPABILITY = CAPABILITY_RESULTS_APPROVE


def _require(actor: Any, capability: str, operation: str) -> None:
    """The API checks the role; the service checks it again for direct callers."""
    if has_capability(actor, capability):
        return
    record_security_event(
        actor=actor,
        action=SecurityEvent.Action.PERMISSION_DENIED,
        resource=f"retest:{operation}",
        detail={"required_capability": capability, "operation": operation},
    )
    raise RetestError("not_authorized", "این عملیات برای نقش شما مجاز نیست.")


def _clean(value: Any) -> str:
    return (value or "").strip()


def _user(actor: Any):
    return actor if getattr(actor, "is_authenticated", False) else None


def _decimal(value: Any, *, field: str, code: str) -> Decimal:
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise RetestError(code, f"{field} باید عدد باشد.") from exc


def _require_reason(reason: str, *, code: str = "reason_required") -> str:
    reason = _clean(reason)
    if not reason:
        raise RetestError(code, "ثبت علت اجباری است.")
    return reason[:500]


def _require_open(cycle: RetestCycle) -> None:
    stored = (
        RetestCycle.objects.filter(pk=cycle.pk)
        .values_list("status", flat=True)
        .first()
    )
    if stored != RetestCycle.Status.OPEN:
        raise RetestError(
            "cycle_closed", "چرخهٔ بسته‌شده رکورد تازه نمی‌پذیرد."
        )


# ------------------------------------------------------------------- cycle


def open_cycle(
    *, actor: Any, sample, method_version: MethodVersion | None = None, reason: str = ""
) -> RetestCycle:
    """Return the open cycle of the sample, or open one (FR-006)."""
    _require(actor, RECORD_CAPABILITY, "open_cycle")
    if sample is None:
        raise RetestError("sample_required", "نمونهٔ چرخه اجباری است.")

    with transaction.atomic():
        existing = RetestCycle.objects.filter(
            sample=sample, status=RetestCycle.Status.OPEN
        ).first()
        if existing is not None:
            if method_version is not None and existing.method_version_id is None:
                existing.method_version = method_version
                existing.save()
            return existing
        return RetestCycle.objects.create(
            sample=sample,
            method_version=method_version,
            reason=_clean(reason)[:500],
            opened_by=_user(actor),
        )


def dilution_warnings(event: DilutionEvent) -> list[str]:
    """Non-blocking notes about a recorded dilution; nothing is refused silently."""
    cycle = event.cycle
    method = cycle.method_version
    if method is None:
        return []
    from apps.rules import limits as limit_rules

    status = limit_rules.limit_status(event.observed_value, method, event.element)
    if status in (limit_rules.LIMIT_WITHIN, limit_rules.LIMIT_BELOW):
        return [
            "observed_within_limits",
            "مقدار ثبت‌شده بیرون از حد بالا نیست؛ رقیق‌سازی ثبت شد و مسدود نشد.",
        ]
    return []


def record_dilution(
    *,
    actor: Any,
    cycle: RetestCycle,
    base_reading: RunReading,
    element: str,
    observed_value: Decimal | str,
    unit: str,
    dilution_factor: Decimal | str,
    reason: str,
) -> DilutionEvent:
    """Record a dilution with its factor, unit and reason (FR-001, FR-005)."""
    _require(actor, RECORD_CAPABILITY, "record_dilution")
    _require_open(cycle)

    element = _clean(element)
    unit = _clean(unit)
    if not element:
        raise RetestError("element_required", "عنصر رقیق‌سازی اجباری است.")
    if not unit:
        raise RetestError("unit_required", "واحد رقیق‌سازی اجباری است.")
    reason = _require_reason(reason, code="dilution_reason_required")

    factor = _decimal(dilution_factor, field="عامل رقیق‌سازی", code="invalid_dilution_factor")
    if factor <= 0:
        raise RetestError(
            "invalid_dilution_factor", "عامل رقیق‌سازی باید بزرگ‌تر از صفر باشد."
        )
    observed = _decimal(observed_value, field="مقدار مشاهده‌شده", code="invalid_observed_value")
    if observed < 0:
        raise RetestError(
            "invalid_observed_value", "مقدار مشاهده‌شده نمی‌تواند منفی باشد."
        )

    with transaction.atomic():
        # The first reading is the base of the link and is kept untouched (FR-002).
        event = DilutionEvent.objects.create(
            cycle=cycle,
            base_reading=base_reading,
            element=element,
            observed_value=observed,
            unit=unit,
            dilution_factor=factor,
            reason=reason,
            actor=_user(actor),
        )
        event.warnings = dilution_warnings(event)
    return event


def request_retest(
    *,
    actor: Any,
    cycle: RetestCycle,
    base_reading: RunReading,
    element: str,
    reason: str,
) -> RetestRequest:
    """Record a request to read the sample again (FR-003)."""
    _require(actor, RECORD_CAPABILITY, "request_retest")
    _require_open(cycle)

    element = _clean(element)
    if not element:
        raise RetestError("element_required", "عنصر درخواست تکرار اجباری است.")
    reason = _require_reason(reason, code="retest_reason_required")

    return RetestRequest.objects.create(
        cycle=cycle,
        base_reading=base_reading,
        element=element,
        reason=reason,
        requested_by=_user(actor),
    )


def record_retest_reading(
    *,
    actor: Any,
    request: RetestRequest,
    value: Decimal | str | None = None,
    unit: str = "",
    device_label: str = "",
    method_version: MethodVersion | None = None,
    reading: RunReading | None = None,
) -> RetestReading:
    """Store a new reading beside the first one; the request stays in history."""
    _require(actor, RECORD_CAPABILITY, "record_retest_reading")
    _require_open(request.cycle)

    if value is None and reading is None:
        raise RetestError(
            "reading_value_required",
            "قرائت مجدد باید مقدار یا ردیف قرائت داشته باشد.",
        )
    number = (
        None
        if value is None
        else _decimal(value, field="مقدار قرائت مجدد", code="invalid_reading_value")
    )
    if number is not None and number < 0:
        raise RetestError(
            "invalid_reading_value", "مقدار قرائت مجدد نمی‌تواند منفی باشد."
        )

    with transaction.atomic():
        row = RetestReading.objects.create(
            request=request,
            reading=reading,
            value=number,
            unit=_clean(unit)[:32],
            device_label=_clean(device_label)[:120],
            method_version=method_version,
            recorded_by=_user(actor),
        )
        RetestRequest.objects.filter(pk=request.pk).update(
            status=RetestRequest.Status.RECEIVED
        )
    return row


def select_reading(
    *,
    actor: Any,
    cycle: RetestCycle,
    selected_reading: RunReading,
    element: str,
    reason: str,
    superseded_reading: RunReading | None = None,
) -> ReadingSelection:
    """Choose the valid reading of an element with a reason and an actor (FR-004)."""
    _require(actor, DECIDE_CAPABILITY, "select_reading")
    _require_open(cycle)

    element = _clean(element)
    if not element:
        raise RetestError("element_required", "عنصر انتخاب قرائت اجباری است.")
    reason = _require_reason(reason, code="selection_reason_required")

    with transaction.atomic():
        previous = (
            ReadingSelection.objects.select_for_update()
            .filter(cycle=cycle, element=element, superseded_at__isnull=True)
            .first()
        )
        if previous is not None and previous.selected_reading_id == selected_reading.pk:
            raise RetestError(
                "reading_already_selected", "همین قرائت از قبل انتخاب شده است."
            )
        if previous is not None:
            ReadingSelection.objects.filter(
                pk=previous.pk, superseded_at__isnull=True
            ).update(superseded_at=timezone.now())

        selection = ReadingSelection.objects.create(
            cycle=cycle,
            element=element,
            selected_reading=selected_reading,
            superseded_reading=superseded_reading
            or (previous.selected_reading if previous is not None else None),
            reason=reason,
            actor=_user(actor),
            supersedes=previous,
        )
        _cycle_event(
            cycle,
            "reading_selected",
            actor,
            reason,
            element=element,
            selected_reading_id=selected_reading.pk,
            superseded_reading_id=selection.superseded_reading_id,
        )
    return selection


def close_cycle(cycle: RetestCycle, *, actor: Any, reason: str) -> RetestCycle:
    """Close a cycle once a retest reading exists; a reason is required (FR-006)."""
    _require(actor, RECORD_CAPABILITY, "close_cycle")
    _require_open(cycle)
    reason = _require_reason(reason, code="close_reason_required")

    has_reading = RetestReading.objects.filter(request__cycle=cycle).exists()
    if not has_reading:
        raise RetestError(
            "cycle_without_result",
            "چرخه بدون قرائت مجدد بسته نمی‌شود؛ وضعیت «باز» می‌ماند.",
        )

    with transaction.atomic():
        locked = RetestCycle.objects.select_for_update().get(pk=cycle.pk)
        locked.status = RetestCycle.Status.CLOSED
        locked.closed_by = _user(actor)
        locked.closed_at = timezone.now()
        locked.close_reason = reason
        locked.save()
        _cycle_event(cycle, "cycle_closed", actor, reason)
    return locked


def _cycle_event(cycle: RetestCycle, action: str, actor: Any, reason: str, **detail) -> None:
    """The cycle trail reuses the append-only rule approval event (004)."""
    if cycle.method_version_id is None:
        return
    _version_event(
        cycle.method_version,
        RuleApprovalEvent.Action.POLICY_CHANGED,
        actor,
        reason,
        cycle_id=cycle.pk,
        retest_action=action,
        **detail,
    )


# ------------------------------------------------------------------- reading


def active_selection(cycle: RetestCycle, element: str) -> ReadingSelection | None:
    return (
        ReadingSelection.objects.filter(
            cycle=cycle, element=element, superseded_at__isnull=True
        )
        .select_related("selected_reading")
        .first()
    )


def provenance(cycle: RetestCycle, element: str) -> dict:
    """Which reading and which dilution the reported value comes from (FR-007)."""
    selection = active_selection(cycle, element)
    dilution = (
        DilutionEvent.objects.filter(cycle=cycle, element=element)
        .order_by("-created_at", "-id")
        .first()
    )
    return {
        "element": element,
        "selected_reading_id": selection.selected_reading_id if selection else None,
        "selected_row": (
            selection.selected_reading.row_number if selection else None
        ),
        "selected_raw_sample_id": (
            selection.selected_reading.raw_sample_id if selection else ""
        ),
        "selection_reason": selection.reason if selection else "",
        "superseded_reading_id": (
            selection.superseded_reading_id if selection else None
        ),
        "dilution_factor": str(dilution.dilution_factor) if dilution else "",
        "dilution_unit": dilution.unit if dilution else "",
        "dilution_reason": dilution.reason if dilution else "",
        "cycle_id": cycle.pk,
        "cycle_status": cycle.status,
    }


def provenance_for_file(source_file) -> dict[tuple[str, str], dict]:
    """Provenance of every mapped sample of a file, keyed by (raw id, element)."""
    mappings = SampleIdMapping.objects.filter(
        source_file=source_file, status=SampleIdMapping.Status.APPROVED
    ).select_related("sample")
    result: dict[tuple[str, str], dict] = {}
    for mapping in mappings:
        cycle = (
            RetestCycle.objects.filter(sample=mapping.sample)
            .order_by("-opened_at", "-id")
            .first()
        )
        if cycle is None:
            continue
        for selection in ReadingSelection.objects.filter(cycle=cycle).select_related(
            "selected_reading"
        ):
            result[(mapping.raw_text, selection.element)] = provenance(
                cycle, selection.element
            )
    return result


def report_provenance(
    source_file, raw_sample_id: str, element: str
) -> dict | None:
    """The provenance of one reported cell, or ``None`` when nothing was recorded."""
    return provenance_for_file(source_file).get((raw_sample_id, element))


__all__ = [
    "active_selection",
    "close_cycle",
    "dilution_warnings",
    "open_cycle",
    "provenance",
    "provenance_for_file",
    "record_dilution",
    "record_retest_reading",
    "report_provenance",
    "request_retest",
    "select_reading",
]
