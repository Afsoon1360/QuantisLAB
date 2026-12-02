"""QC evaluation independent from any correction decision (005 US1).

``evaluate_control`` only writes a :class:`QcEvaluation`; it never touches a result
value, so an accepted QC can never multiply a sample result by itself (A05, A27).
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from apps.imports.models import MeasuredValue, RunReading, UploadedFile
from apps.rules.models import QcRuleVersion
from apps.rules.services import assert_within_rule, criterion_limit

from .errors import EngineError
from .models import QcEvaluation
from .qc_kinds import (
    QcKind,
    absolute_bias_percent,
    recovery_percent,
    relative_percent_difference,
    rsd_percent,
    signed_bias_percent,
    spike_recovery_percent,
    within_limits,
)

WITHIN = "within"


def _unit_mismatch(unit: str, rule: QcRuleVersion) -> bool:
    """Units only have to match for a concentration criterion.

    A recovery/bias/RPD/RSD rule stores percentages in ``unit`` while the observed
    value is a concentration; comparing those two would refuse every valid recovery.
    """
    if rule.comparison_basis != "absolute_concentration":
        return False
    if not unit or not rule.unit:
        return False
    return unit.strip().lower() != rule.unit.strip().lower()


def evaluate_control(
    *,
    source_file: UploadedFile,
    element: str,
    rule: QcRuleVersion | None,
    qc_kind: str = QcKind.RECOVERY,
    qc_type: str = "",
    reading: RunReading | None = None,
    observed: Decimal | None = None,
    reference: Decimal | None = None,
    unit: str = "",
    concentration: Decimal | None = None,
    pair_values: dict[str, Decimal] | None = None,
    persist: bool = True,
) -> QcEvaluation:
    """Evaluate one control value against its stored rule.

    A missing rule or reference yields ``undefined_rule``/``unknown``; invalid input
    yields ``needs_review``. No branch invents a threshold or a numeric substitute.
    """
    detail: dict[str, Any] = {"qc_kind": qc_kind}
    value: Decimal | None = None
    criterion: Decimal | None = None

    if rule is None or rule.status != QcRuleVersion.Status.APPROVED:
        status = QcEvaluation.Status.UNDEFINED_RULE
        detail["reason"] = "rule_missing_or_not_approved"
    elif _unit_mismatch(unit, rule):
        status = QcEvaluation.Status.NEEDS_REVIEW
        detail["reason"] = "unit_mismatch"
        detail["units"] = {"value": unit, "rule": rule.unit}
    elif qc_kind in {QcKind.RECOVERY, QcKind.SPIKE} and reference is None:
        status = QcEvaluation.Status.UNKNOWN
        detail["reason"] = "reference_missing"
    else:
        try:
            value = _compute(
                qc_kind=qc_kind,
                observed=observed,
                reference=reference,
                pair_values=pair_values,
            )
            if qc_kind == QcKind.BLANK:
                verdict = assert_within_rule(rule, value, concentration)
                criterion = Decimal(verdict["limit"])
                status = (
                    QcEvaluation.Status.ACCEPTED
                    if verdict["passed"]
                    else QcEvaluation.Status.REJECTED
                )
            else:
                near_floor = (
                    concentration is not None
                    and rule.concentration_floor is not None
                    and concentration < rule.concentration_floor
                )
                criterion = criterion_limit(rule, concentration)
                if near_floor:
                    # A24: below the floor the method prescribes its own criterion
                    # (a tolerance), so the general lower/upper band does not apply.
                    accepted = abs(value) <= abs(criterion)
                else:
                    accepted = within_limits(
                        value, rule.lower_limit, rule.upper_limit
                    )
                status = (
                    QcEvaluation.Status.ACCEPTED
                    if accepted
                    else QcEvaluation.Status.REJECTED
                )
        except EngineError as exc:
            value = None
            status = QcEvaluation.Status.NEEDS_REVIEW
            detail["reason"] = exc.code
            detail["message"] = exc.message

    detail.setdefault("note", _NOTE[status])
    evaluation = QcEvaluation(
        source_file=source_file,
        reading=reading,
        element=element,
        qc_kind=qc_kind,
        qc_type=qc_type[:32],
        rule=rule,
        observed=observed,
        reference=reference,
        criterion=criterion,
        value=value,
        unit=unit[:32],
        status=status,
        detail=detail,
    )
    if persist:
        evaluation.save()
    return evaluation


_NOTE = {
    QcEvaluation.Status.ACCEPTED: "QC در محدودهٔ نسخهٔ مصوب است؛ این قبولی مجوز تصحیح نیست.",
    QcEvaluation.Status.REJECTED: "QC بیرون از حد نسخهٔ روش است؛ بازبینی لازم است.",
    QcEvaluation.Status.UNKNOWN: "مقدار مرجع در دسترس نیست؛ QC نامشخص است.",
    QcEvaluation.Status.UNDEFINED_RULE: "برای این کنترل قانون تأییدشده‌ای وجود ندارد.",
    QcEvaluation.Status.NEEDS_REVIEW: "ورودی برای ارزیابی معتبر نیست؛ بررسی دستی لازم است.",
}


def _compute(
    *,
    qc_kind: str,
    observed: Decimal | None,
    reference: Decimal | None,
    pair_values: dict[str, Decimal] | None,
) -> Decimal:
    if qc_kind == QcKind.RECOVERY:
        return recovery_percent(observed, reference)
    if qc_kind == QcKind.BLANK:
        if observed is None:
            raise EngineError("missing_observed", "مقدار مشاهده‌شدهٔ بلنک موجود نیست.")
        return Decimal(observed)
    if qc_kind == QcKind.SPIKE:
        values = pair_values or {}
        return spike_recovery_percent(
            values.get("spiked"), values.get("unspiked"), values.get("added")
        )
    if qc_kind == QcKind.DUPLICATE:
        values = pair_values or {}
        return relative_percent_difference(values.get("first"), values.get("second"))
    if qc_kind == QcKind.RSD:
        values = pair_values or {}
        readings = values.get("readings") or []
        return rsd_percent(readings)
    raise EngineError("unknown_qc_kind", f"نوع کنترل ناشناخته است: {qc_kind}")


def bias_metrics(observed: Decimal, reference: Decimal) -> dict[str, str]:
    """Signed and absolute bias, both named explicitly for the report (spec §7.2)."""
    return {
        "recovery_percent": str(recovery_percent(observed, reference)),
        "signed_bias_percent": str(signed_bias_percent(observed, reference)),
        "absolute_bias_percent": str(absolute_bias_percent(observed, reference)),
    }


def latest_status(source_file: UploadedFile, element: str) -> str:
    """The most recent QC verdict for an element in this file, or ``unknown``."""
    row = (
        QcEvaluation.objects.filter(source_file=source_file, element=element)
        .order_by("-created_at", "-id")
        .first()
    )
    return row.status if row else QcEvaluation.Status.UNKNOWN


def value_for(reading: RunReading, element: str) -> MeasuredValue | None:
    return reading.values.filter(element=element).first()


__all__ = [
    "WITHIN",
    "bias_metrics",
    "evaluate_control",
    "latest_status",
    "value_for",
]
