"""Measurement limits, number policy and qualifier policy (015).

Rules enforced here, not in the UI:

* the four limits stay separate rows; nothing in code supplies a default value,
  unit or significant digit (FR-001, FR-006);
* a limit is written on a draft version only, so an approved method keeps the limits
  it was approved with and an issued report keeps the limits of its own day (FR-007);
* an unconfirmed limit kind is never displayed as "MDL"; it carries the neutral label
  ``NEUTRAL_LABEL`` until the technical manager confirms the meaning (FR-002);
* a publication needs a ``low_report`` limit for every reported element; a missing
  limit blocks the official report instead of guessing a number (FR-008).
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.db import transaction

from .models import (
    MeasurementLimit,
    MethodVersion,
    NumberPolicy,
    QualifierPolicy,
    RuleApprovalEvent,
)
from .services import RulesError, _require_manager, _version_event

#: Neutral display label for a limit whose scientific meaning is not confirmed.
NEUTRAL_LABEL = "حد گزارش فعلی"

#: Status values the display layer consumes; the engine never writes them.
LIMIT_BELOW = "below"
LIMIT_WITHIN = "within"
LIMIT_ABOVE = "above"
LIMIT_UNKNOWN = "unknown"

MAX_SIGNIFICANT_DIGITS = 6
MIN_SIGNIFICANT_DIGITS = 1


def _require_draft(method: MethodVersion) -> None:
    if method.status != MethodVersion.Status.DRAFT:
        raise RulesError(
            "version_locked",
            "حد و سیاست فقط روی نسخهٔ پیش‌نویس ثبت می‌شود؛ از نسخهٔ مصوب پیش‌نویس جدید بسازید.",
        )


def _clean(value: Any) -> str:
    return (value or "").strip()


def limit_label(row: MeasurementLimit) -> str:
    """The label shown to a reader; an unconfirmed meaning stays neutral (FR-002)."""
    if not row.meaning_confirmed:
        return NEUTRAL_LABEL
    return row.Kind(row.limit_kind).label


def limit_for(
    method: MethodVersion, element: str, limit_kind: str
) -> MeasurementLimit | None:
    return MeasurementLimit.objects.filter(
        method_version=method, element=element, limit_kind=limit_kind
    ).first()


def limits_for(method: MethodVersion) -> dict[str, dict[str, MeasurementLimit]]:
    """Every stored limit of a version, grouped by element and kind."""
    grouped: dict[str, dict[str, MeasurementLimit]] = {}
    for row in MeasurementLimit.objects.filter(method_version=method):
        grouped.setdefault(row.element, {})[row.limit_kind] = row
    return grouped


def policy_for(method: MethodVersion) -> QualifierPolicy | None:
    return QualifierPolicy.objects.filter(method_version=method).first()


def number_policy_for(method: MethodVersion, element: str) -> NumberPolicy | None:
    return NumberPolicy.objects.filter(
        method_version=method, element=element
    ).first()


# --------------------------------------------------------------------- writing


def set_limit(
    method: MethodVersion,
    *,
    actor: Any,
    element: str,
    limit_kind: str,
    value: Decimal | str,
    unit: str,
    note: str = "",
    meaning_confirmed: bool = False,
) -> MeasurementLimit:
    """Store one limit on a draft version; no value or unit is invented here."""
    _require_manager(actor, operation="set_limit")
    _require_draft(method)

    element = _clean(element)
    unit = _clean(unit)
    if not element:
        raise RulesError("element_required", "عنصر حد اجباری است.")
    if not unit:
        raise RulesError("unit_required", "واحد حد اجباری است.")
    allowed = {choice for choice, _label in MeasurementLimit.Kind.choices}
    if limit_kind not in allowed:
        raise RulesError(
            "invalid_limit_kind",
            "نوع حد باید mdl، loq، low_report یا high_linear باشد.",
        )
    try:
        number = Decimal(str(value))
    except Exception as exc:  # noqa: BLE001 - reported as a rule error
        raise RulesError("invalid_limit_value", "مقدار حد باید عدد باشد.") from exc
    if number < 0:
        raise RulesError("invalid_limit_value", "مقدار حد نمی‌تواند منفی باشد.")

    with transaction.atomic():
        # FR-001: all four limits of an element share one unit; a silent conversion
        # of a limit unit would fabricate a scientific claim.
        for other in MeasurementLimit.objects.filter(
            method_version=method, element=element
        ).exclude(limit_kind=limit_kind):
            if other.unit.strip().lower() != unit.lower():
                raise RulesError(
                    "unit_mismatch",
                    f"واحد حد با حد دیگر همین عنصر یکسان نیست ({other.unit}).",
                )

        row, created = MeasurementLimit.objects.update_or_create(
            method_version=method,
            element=element,
            limit_kind=limit_kind,
            defaults={
                "value": number,
                "unit": unit,
                "note": (note or "")[:500],
                "meaning_confirmed": bool(meaning_confirmed),
                "created_by": actor if getattr(actor, "is_authenticated", False) else None,
            },
        )
        _assert_ordered(method, element)
        _version_event(
            method,
            RuleApprovalEvent.Action.LIMIT_CHANGED,
            actor,
            note,
            element=element,
            limit_kind=limit_kind,
            value=str(row.value),
            unit=row.unit,
            created=created,
        )
    return row


def _assert_ordered(method: MethodVersion, element: str) -> None:
    low = limit_for(method, element, MeasurementLimit.Kind.LOW_REPORT)
    high = limit_for(method, element, MeasurementLimit.Kind.HIGH_LINEAR)
    if low is not None and high is not None and low.value > high.value:
        raise RulesError(
            "limit_order_invalid",
            "حد پایین گزارش نمی‌تواند از حد بالا بزرگ‌تر باشد.",
        )
    mdl = limit_for(method, element, MeasurementLimit.Kind.MDL)
    loq = limit_for(method, element, MeasurementLimit.Kind.LOQ)
    if mdl is not None and loq is not None and mdl.value > loq.value:
        raise RulesError(
            "limit_order_invalid",
            "حد تشخیص (MDL) نمی‌تواند از حد کمّی‌سازی (LOQ) بزرگ‌تر باشد.",
        )


def set_number_policy(
    method: MethodVersion,
    *,
    actor: Any,
    element: str,
    significant_digits: int,
    rounding_mode: str = "half_up",
    uncertainty_text: str = "",
    note: str = "",
) -> NumberPolicy:
    """Store the display digits of one element; the stored value never changes."""
    _require_manager(actor, operation="set_number_policy")
    _require_draft(method)

    element = _clean(element)
    if not element:
        raise RulesError("element_required", "عنصر سیاست اعداد اجباری است.")
    if not MIN_SIGNIFICANT_DIGITS <= int(significant_digits) <= MAX_SIGNIFICANT_DIGITS:
        raise RulesError(
            "invalid_significant_digits",
            "تعداد ارقام معنادار باید بین ۱ و ۶ باشد.",
        )
    modes = {choice for choice, _label in NumberPolicy.ROUNDING_MODES}
    if rounding_mode not in modes:
        raise RulesError(
            "invalid_rounding_mode", "روش گرد‌کردن باید half_up یا half_even باشد."
        )

    with transaction.atomic():
        row, created = NumberPolicy.objects.update_or_create(
            method_version=method,
            element=element,
            defaults={
                "significant_digits": int(significant_digits),
                "rounding_mode": rounding_mode,
                "uncertainty_text": (uncertainty_text or "").strip()[:200],
                "note": (note or "")[:500],
            },
        )
        _version_event(
            method,
            RuleApprovalEvent.Action.POLICY_CHANGED,
            actor,
            note,
            policy="number",
            element=element,
            significant_digits=row.significant_digits,
            created=created,
        )
    return row


def set_qualifier_policy(
    method: MethodVersion,
    *,
    actor: Any,
    under_limit_style: str = "undefined",
    over_limit_style: str = "undefined",
    negative_behavior: str = "undefined",
    zero_behavior: str = "undefined",
    note: str = "",
) -> QualifierPolicy:
    """Store how ``<``, ``>``, a negative and a zero value are displayed (FR-003)."""
    _require_manager(actor, operation="set_qualifier_policy")
    _require_draft(method)

    checks = (
        ("under_limit_style", under_limit_style, QualifierPolicy.UNDER_LIMIT_STYLES),
        ("over_limit_style", over_limit_style, QualifierPolicy.OVER_LIMIT_STYLES),
        ("negative_behavior", negative_behavior, QualifierPolicy.NEGATIVE_STYLES),
        ("zero_behavior", zero_behavior, QualifierPolicy.ZERO_STYLES),
    )
    for name, value, choices in checks:
        if value not in {choice for choice, _label in choices}:
            raise RulesError("invalid_policy_value", f"مقدار {name} مجاز نیست.")

    with transaction.atomic():
        row, created = QualifierPolicy.objects.update_or_create(
            method_version=method,
            defaults={
                "under_limit_style": under_limit_style,
                "over_limit_style": over_limit_style,
                "negative_behavior": negative_behavior,
                "zero_behavior": zero_behavior,
                "note": (note or "")[:500],
            },
        )
        _version_event(
            method,
            RuleApprovalEvent.Action.POLICY_CHANGED,
            actor,
            note,
            policy="qualifier",
            under_limit_style=under_limit_style,
            over_limit_style=over_limit_style,
            negative_behavior=negative_behavior,
            zero_behavior=zero_behavior,
            created=created,
        )
    return row


# ---------------------------------------------------------------------- reading


def limit_status(
    value: Decimal | None, method: MethodVersion, element: str
) -> str:
    """``below``/``within``/``above``/``unknown``; the value itself is untouched."""
    if value is None:
        return LIMIT_UNKNOWN
    low = limit_for(method, element, MeasurementLimit.Kind.LOW_REPORT)
    high = limit_for(method, element, MeasurementLimit.Kind.HIGH_LINEAR)
    if low is None and high is None:
        return LIMIT_UNKNOWN
    if low is not None and value < low.value:
        return LIMIT_BELOW
    if high is not None and value > high.value:
        return LIMIT_ABOVE
    return LIMIT_WITHIN


def missing_report_limits(
    method: MethodVersion, elements: list[str]
) -> list[str]:
    """Reported elements without a ``low_report`` limit; a non-empty list blocks."""
    missing = []
    for element in elements:
        if limit_for(method, element, MeasurementLimit.Kind.LOW_REPORT) is None:
            missing.append(element)
    return missing


def snapshot_limits(method: MethodVersion, elements: list[str]) -> dict:
    """A JSON copy of the limits of this version, frozen into an issued report."""
    snapshot: dict[str, Any] = {"method_version_id": method.pk, "elements": {}}
    for element in elements:
        rows = MeasurementLimit.objects.filter(
            method_version=method, element=element
        ).order_by("limit_kind")
        snapshot["elements"][element] = {
            row.limit_kind: {
                "value": str(row.value),
                "unit": row.unit,
                "meaning_confirmed": row.meaning_confirmed,
                "label": limit_label(row),
            }
            for row in rows
        }
    return snapshot


def limits_payload(method: MethodVersion) -> dict:
    """The API shape of every limit of a version."""
    return {
        "method_version_id": method.pk,
        "limits": [
            {
                "id": row.pk,
                "element": row.element,
                "limit_kind": row.limit_kind,
                "value": str(row.value),
                "unit": row.unit,
                "meaning_confirmed": row.meaning_confirmed,
                "label": limit_label(row),
                "note": row.note,
            }
            for row in MeasurementLimit.objects.filter(method_version=method).order_by(
                "element", "limit_kind"
            )
        ],
    }


def number_policy_payload(method: MethodVersion) -> dict:
    return {
        "method_version_id": method.pk,
        "policies": [
            {
                "element": row.element,
                "significant_digits": row.significant_digits,
                "rounding_mode": row.rounding_mode,
                "uncertainty_text": row.uncertainty_text,
                "note": row.note,
            }
            for row in NumberPolicy.objects.filter(method_version=method).order_by(
                "element"
            )
        ],
    }


def qualifier_policy_payload(method: MethodVersion) -> dict:
    row = policy_for(method)
    if row is None:
        return {
            "method_version_id": method.pk,
            "defined": False,
            "under_limit_style": "undefined",
            "over_limit_style": "undefined",
            "negative_behavior": "undefined",
            "zero_behavior": "undefined",
            "note": "",
        }
    return {
        "method_version_id": method.pk,
        "defined": row.is_defined,
        "under_limit_style": row.under_limit_style,
        "over_limit_style": row.over_limit_style,
        "negative_behavior": row.negative_behavior,
        "zero_behavior": row.zero_behavior,
        "note": row.note,
    }


__all__ = [
    "LIMIT_ABOVE",
    "LIMIT_BELOW",
    "LIMIT_UNKNOWN",
    "LIMIT_WITHIN",
    "MAX_SIGNIFICANT_DIGITS",
    "MIN_SIGNIFICANT_DIGITS",
    "NEUTRAL_LABEL",
    "limit_for",
    "limit_label",
    "limit_status",
    "limits_for",
    "limits_payload",
    "missing_report_limits",
    "number_policy_for",
    "number_policy_payload",
    "policy_for",
    "qualifier_policy_payload",
    "set_limit",
    "set_number_policy",
    "set_qualifier_policy",
    "snapshot_limits",
]
