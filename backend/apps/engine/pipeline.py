"""Run pipeline: turn stored raw values into versioned result values (005 US2–US5).

Rules of this module:
* the input is only the stored raw data and an approved method version;
* ``off`` and ``preview`` never change the official value;
* ``approved_auto`` needs all six guards and stores the refusal otherwise;
* an out-of-range value is referred to dilution/re-read, never corrected;
* the same file and method version always produce the same numbers (A13).
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.db import transaction

from apps.imports.models import MeasuredValue, RunReading, UploadedFile
from apps.imports.parser.constants import KIND_SAMPLE
from apps.rules.models import CorrectionRuleVersion, MethodVersion
from apps.rules.services import RulesError

from .corrections import (
    ConversionType,
    apply_fixed_factor,
    qc_factor,
    subtract_blank,
)
from .decimal_context import configure
from .errors import EngineError
from .guards import can_apply_auto
from .models import CalculationTrace, CorrectionApplication, ResultValue
from .qc import latest_status

configure()


def process_file(
    source_file: UploadedFile,
    method: MethodVersion,
    *,
    linear_upper: dict[str, Decimal] | None = None,
    dilution_factors: dict[int, Decimal] | None = None,
    qc_observations: dict[str, dict[str, Decimal]] | None = None,
    device_applied_blank: bool | None = None,
    actor: Any = None,
) -> dict[str, Any]:
    """Compute result values for every numeric sample reading in a file.

    ``linear_upper`` carries the per-element upper linear limit (feature 015 owns the
    stored limits; until then the caller passes the approved value explicitly).
    ``dilution_factors`` is keyed by reading id and holds the recorded dilution.
    """
    if method.status != MethodVersion.Status.APPROVED:
        raise EngineError(
            "method_not_approved", "پردازش فقط با نسخهٔ مصوب روش انجام می‌شود."
        )
    if method.is_hypothetical and method.execution_mode == "approved_auto":
        raise EngineError(
            "hypothetical_auto", "نسخهٔ فرضی هرگز اجازهٔ اعمال خودکار ندارد."
        )

    linear_upper = linear_upper or {}
    dilution_factors = dilution_factors or {}
    qc_observations = qc_observations or {}

    summary = {
        "created": 0,
        "existing": 0,
        "applied": 0,
        "refused": 0,
        "needs_review": 0,
        "retest_required": 0,
        "execution_mode": method.execution_mode,
    }

    readings = RunReading.objects.filter(
        source_file=source_file, kind=KIND_SAMPLE
    ).prefetch_related("values")
    for reading in readings:
        for measured in reading.values.all():
            if measured.numeric_value is None:
                # Text/empty/less-than values keep their raw state (A23); no number is
                # invented here.
                continue
            outcome = _process_value(
                source_file=source_file,
                method=method,
                reading=reading,
                measured=measured,
                linear_upper=linear_upper,
                dilution_factors=dilution_factors,
                qc_observations=qc_observations,
                device_applied_blank=device_applied_blank,
            )
            key = outcome["outcome"]
            if key in summary:
                summary[key] += 1
    return summary


def _process_value(
    *,
    source_file: UploadedFile,
    method: MethodVersion,
    reading: RunReading,
    measured: MeasuredValue,
    linear_upper: dict[str, Decimal],
    dilution_factors: dict[int, Decimal],
    qc_observations: dict[str, dict[str, Decimal]],
    device_applied_blank: bool | None,
) -> dict[str, Any]:
    raw: Decimal = measured.numeric_value
    element = measured.element

    existing = ResultValue.objects.filter(
        measured_value=measured, method_version=method
    ).first()
    if existing is not None:
        return {"outcome": "existing", "result": existing}

    qc_status = latest_status(source_file, element)
    upper = linear_upper.get(element)
    out_of_range = upper is not None and raw > upper

    rules = list(
        CorrectionRuleVersion.objects.filter(
            method_version=method, status=CorrectionRuleVersion.Status.APPROVED
        )
    )
    conflicts = _has_conflict(rules)
    rule = rules[0] if rules else None

    factor: Decimal | None = None
    conversion = ConversionType.NONE
    proposed: Decimal | None = None
    detail: dict[str, Any] = {"rules": len(rules)}
    refusal = ""

    if out_of_range:
        status = ResultValue.Status.RETEST_OR_DILUTION_REQUIRED
        refusal = "out_of_linear_range"
    elif rule is None:
        status = ResultValue.Status.UNDEFINED
        refusal = "no_approved_correction_rule"
    else:
        conversion, factor, proposed, refusal = _propose(
            rule=rule,
            raw=raw,
            measured=measured,
            reading=reading,
            dilution_factors=dilution_factors,
            qc_observations=qc_observations,
            device_applied_blank=device_applied_blank,
        )
        status = ResultValue.Status.OK

    official = raw
    applied = False
    if not out_of_range and rule is not None and method.execution_mode == "approved_auto":
        guard = can_apply_auto(
            method=method,
            rule=rule,
            qc_status=qc_status,
            factor=factor if conversion != ConversionType.BLANK_SUBTRACTION else Decimal(1),
            unit_matches=not _unit_mismatch(measured.unit, rule),
            within_range=_within_range(rule, raw, factor),
            conflicts=conflicts,
            extrapolated=refusal == "no_extrapolation",
        )
        detail["guards"] = guard.checks
        if guard.allowed and proposed is not None:
            official = proposed
            applied = True
            status = ResultValue.Status.OK
        else:
            refusal = refusal or ",".join(guard.reasons)
            status = ResultValue.Status.NEEDS_REVIEW
    elif method.execution_mode == "preview" and status == ResultValue.Status.OK:
        status = ResultValue.Status.OK

    with transaction.atomic():
        result = ResultValue.objects.create(
            source_file=source_file,
            reading=reading,
            measured_value=measured,
            element=element,
            method_version=method,
            execution_mode=method.execution_mode,
            raw_value=raw,
            proposed_value=proposed if method.execution_mode != "off" else None,
            official_value=official,
            unit=measured.unit,
            status=status,
            note=refusal[:500],
            qc_evaluation=_latest_qc(source_file, element),
        )
        _write_trace(result, measured, raw, method, applied, official, refusal, detail)
        if rule is not None:
            CorrectionApplication.objects.create(
                result=result,
                rule=rule,
                conversion=conversion,
                status=(
                    CorrectionApplication.Status.APPLIED
                    if applied
                    else CorrectionApplication.Status.REFUSED
                ),
                input_value=raw,
                factor=factor,
                output_value=official if applied else None,
                reason=refusal[:500],
                detail=detail,
            )
    if applied:
        outcome = "applied"
    elif status == ResultValue.Status.NEEDS_REVIEW:
        outcome = "needs_review"
    elif status == ResultValue.Status.RETEST_OR_DILUTION_REQUIRED:
        outcome = "retest_required"
    elif rule is not None:
        outcome = "refused"
    else:
        outcome = "created"
    return {"outcome": outcome, "result": result}


def _latest_qc(source_file: UploadedFile, element: str):
    from .models import QcEvaluation

    return (
        QcEvaluation.objects.filter(source_file=source_file, element=element)
        .order_by("-created_at", "-id")
        .first()
    )


def _has_conflict(rules: list[CorrectionRuleVersion]) -> bool:
    codes = {rule.rule_set_code for rule in rules}
    if len(codes) < 2:
        return False
    signatures = {(rule.correction_type, rule.unit, rule.max_factor) for rule in rules}
    return len(signatures) > 1


def _unit_mismatch(value_unit: str, rule: CorrectionRuleVersion) -> bool:
    if not value_unit or not rule.unit:
        return False
    return value_unit.strip().lower() != rule.unit.strip().lower()


def _within_range(
    rule: CorrectionRuleVersion, raw: Decimal, factor: Decimal | None
) -> bool:
    if rule.min_observed is not None and raw < rule.min_observed:
        return False
    if rule.max_factor is not None and factor is not None and factor > rule.max_factor:
        return False
    return True


def _propose(
    *,
    rule: CorrectionRuleVersion,
    raw: Decimal,
    measured: MeasuredValue,
    reading: RunReading,
    dilution_factors: dict[int, Decimal],
    qc_observations: dict[str, dict[str, Decimal]],
    device_applied_blank: bool | None,
) -> tuple[str, Decimal | None, Decimal | None, str]:
    """Return (conversion, factor, proposed, refusal_code)."""
    try:
        if rule.correction_type == "blank_subtraction":
            blank = qc_observations.get(measured.element, {}).get("blank")
            if blank is None:
                return ConversionType.BLANK_SUBTRACTION, None, None, "blank_missing"
            if device_applied_blank is None:
                return (
                    ConversionType.BLANK_SUBTRACTION,
                    None,
                    None,
                    "device_blank_state_unknown",
                )
            value = subtract_blank(
                raw,
                blank,
                device_already_applied=device_applied_blank,
                unit_matches=not _unit_mismatch(measured.unit, rule),
            )
            return ConversionType.BLANK_SUBTRACTION, None, value, ""

        factor = dilution_factors.get(reading.pk)
        if factor is None:
            observed = qc_observations.get(measured.element, {})
            reference = observed.get("reference")
            measured_qc = observed.get("observed")
            if reference is not None and measured_qc is not None:
                factor = qc_factor(reference, measured_qc)
                if not _within_range(rule, raw, factor):
                    return ConversionType.QC_FACTOR, factor, None, "factor_out_of_range"
                value = apply_fixed_factor(
                    raw,
                    factor,
                    max_factor=rule.max_factor,
                    unit_matches=not _unit_mismatch(measured.unit, rule),
                )
                return ConversionType.QC_FACTOR, factor, value, ""
            return ConversionType.FIXED_FACTOR, None, None, "factor_missing"
        if not _within_range(rule, raw, factor):
            return ConversionType.FIXED_FACTOR, factor, None, "factor_out_of_range"
        value = apply_fixed_factor(
            raw,
            factor,
            max_factor=rule.max_factor,
            unit_matches=not _unit_mismatch(measured.unit, rule),
        )
        return ConversionType.FIXED_FACTOR, factor, value, ""
    except EngineError as exc:
        return ConversionType.NONE, None, None, exc.code


def _write_trace(
    result: ResultValue,
    measured: MeasuredValue,
    raw: Decimal,
    method: MethodVersion,
    applied: bool,
    official: Decimal,
    refusal: str,
    detail: dict[str, Any],
) -> None:
    CalculationTrace.objects.create(
        result=result,
        step_no=1,
        label="raw_value",
        input_value=None,
        output_value=raw,
        detail={
            "source_cell": measured.source_cell,
            "sheet": measured.source_sheet,
            "value_state": measured.value_state,
            "wavelength_nm": str(measured.wavelength_nm) if measured.wavelength_nm else "",
        },
    )
    CalculationTrace.objects.create(
        result=result,
        step_no=2,
        label="execution_mode",
        input_value=None,
        output_value=None,
        detail={"mode": method.execution_mode, "method_version": method.version_number},
    )
    CalculationTrace.objects.create(
        result=result,
        step_no=3,
        label="correction",
        input_value=raw,
        output_value=applied,
        detail={"applied": applied, "refusal": refusal, **detail},
    )
    CalculationTrace.objects.create(
        result=result,
        step_no=4,
        label="official_value",
        input_value=raw,
        output_value=official,
        detail={"applied": applied},
    )


def process_value_qc_only(*, method: MethodVersion, measured: MeasuredValue) -> dict:
    """Helper kept explicit: QC evaluation never reaches this pipeline's writes."""
    raise RulesError(
        "qc_is_separate",
        "ارزیابی QC از مسیر جدا انجام می‌شود؛ این تابع هیچ نتیجه‌ای نمی‌نویسد.",
    )


__all__ = ["process_file"]
