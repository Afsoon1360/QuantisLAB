"""Read-only numeric preview of a stored rule (012 T004).

The endpoint computes with the engine formulas of plan 005 and the limits stored in
one rule version. It never writes a QC evaluation, an event or a result, so an
operator can see what a change would do before anyone approves it. No formula text is
accepted from the client: the control kind chooses one of the implemented formulas.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from apps.engine.errors import EngineError
from apps.engine.qc_kinds import (
    QcKind,
    recovery_percent,
    relative_percent_difference,
    rsd_percent,
    spike_recovery_percent,
    within_limits,
)
from apps.rules.models import QcRuleVersion
from apps.rules.services import RulesError, criterion_limit, detect_conflicts

PREVIEW_LABEL = "نمونهٔ آموزشی، نه دادهٔ آزمایشگاه"


def _as_decimal(value: Any, *, field: str) -> Decimal:
    if value is None:
        raise RulesError("missing_input", f"مقدار «{field}» برای پیش‌نمایش اجباری است.")
    if not isinstance(value, Decimal):
        value = Decimal(str(value))
    if not value.is_finite():
        raise RulesError("invalid_number", f"مقدار «{field}» متناهی نیست.")
    return value


def _unit_mismatch(unit: str, rule: QcRuleVersion) -> bool:
    """Only a concentration criterion compares concentrations, so only then do units matter."""
    if rule.comparison_basis != "absolute_concentration":
        return False
    if not unit or not rule.unit:
        return False
    return unit.strip().lower() != rule.unit.strip().lower()


def _computed_value(kind: str, payload: dict) -> Decimal:
    if kind == QcKind.RECOVERY:
        return recovery_percent(payload.get("observed"), payload.get("reference"))
    if kind == QcKind.BLANK:
        return _as_decimal(payload.get("observed"), field="observed")
    if kind == QcKind.SPIKE:
        return spike_recovery_percent(
            payload.get("spiked"), payload.get("unspiked"), payload.get("added")
        )
    if kind == QcKind.DUPLICATE:
        return relative_percent_difference(payload.get("first"), payload.get("second"))
    if kind == QcKind.RSD:
        readings = payload.get("readings") or []
        return rsd_percent(readings)
    raise RulesError("unknown_qc_kind", f"نوع کنترل ناشناخته است: {kind}")


def preview_rule(rule: QcRuleVersion, payload: dict) -> dict:
    """Compute one hypothetical observation; the caller persists nothing."""
    kind = payload["qc_kind"]
    unit = (payload.get("unit") or "").strip()
    concentration = payload.get("concentration")

    if _unit_mismatch(unit, rule):
        raise RulesError(
            "unit_mismatch",
            f"واحد ورودی ({unit}) با واحد قاعده ({rule.unit}) یکی نیست؛ پیش‌نمایش انجام نشد.",
        )

    try:
        value = _computed_value(kind, payload)
    except EngineError as exc:
        raise RulesError(exc.code, exc.message) from exc

    warnings: list[str] = []
    if kind != QcKind.BLANK:
        near_floor = (
            concentration is not None
            and rule.concentration_floor is not None
            and concentration < rule.concentration_floor
        )
        try:
            criterion = criterion_limit(rule, concentration)
        except RulesError as exc:
            raise RulesError(exc.code, exc.message) from exc
        if near_floor:
            passed = abs(value) <= abs(criterion)
            warnings.append(
                "غلظت زیر کف روش است؛ معیار ویژهٔ نزدیک LOQ نسخهٔ روش به کار رفت."
            )
        else:
            passed = within_limits(value, rule.lower_limit, rule.upper_limit)
    else:
        try:
            criterion = criterion_limit(rule, concentration)
        except RulesError as exc:
            raise RulesError(exc.code, exc.message) from exc
        passed = value <= criterion

    conflicts = detect_conflicts(rule)
    if conflicts:
        warnings.append(
            "در همین دامنه قاعدهٔ مصوب دیگری با حد متفاوت وجود دارد؛ تا رفع تعارض، تأیید مسدود است."
        )

    return {
        "label": PREVIEW_LABEL,
        "persisted": False,
        "rule_id": rule.pk,
        "rule_set_code": rule.rule_set_code,
        "version_number": rule.version_number,
        "rule_status": rule.status,
        "qc_kind": kind,
        "unit": unit or rule.unit,
        "value": str(value),
        "criterion": str(criterion),
        "lower_limit": None if rule.lower_limit is None else str(rule.lower_limit),
        "upper_limit": None if rule.upper_limit is None else str(rule.upper_limit),
        "passed": passed,
        "verdict": "pass" if passed else "review",
        "conflicts": conflicts,
        "warnings": warnings,
        "note": "" if passed else "مقدار از حد نسخهٔ قاعده بیرون است؛ بازبینی لازم است.",
    }


__all__ = ["PREVIEW_LABEL", "preview_rule"]
