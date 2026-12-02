"""Permitted conversion primitives (005 FR-007 … FR-012).

A conversion is a small, named operation with explicit guards; user-supplied formulas
do not exist. Refusals raise :class:`EngineError` and never return a substituted value.
"""
from __future__ import annotations

from decimal import Decimal

from django.db import models

from .errors import EngineError
from .qc_kinds import _dec


class ConversionType(models.TextChoices):
    NONE = "none", "بدون تبدیل"
    FIXED_FACTOR = "fixed_factor", "ضریب ثابت"
    QC_FACTOR = "qc_factor", "ضریب مبتنی بر QC"
    TIME_INTERPOLATED = "time_interpolated", "ضریب درون‌یابی زمانی"
    BLANK_SUBTRACTION = "blank_subtraction", "کسر بلنک"


def apply_fixed_factor(
    value: object,
    factor: object,
    *,
    max_factor: Decimal | None = None,
    unit_matches: bool = True,
) -> Decimal:
    if not unit_matches:
        raise EngineError("unit_mismatch", "واحد مقدار و ضریب یکسان نیست.")
    factor_d = _dec(factor, field="factor")
    if factor_d <= 0:
        raise EngineError("invalid_factor", "ضریب باید بزرگ‌تر از صفر باشد.")
    if max_factor is not None and factor_d > max_factor:
        raise EngineError(
            "factor_out_of_range", "ضریب بیرون از بازهٔ مجاز نسخهٔ روش است."
        )
    return _dec(value, field="value") * factor_d


def qc_factor(reference: object, observed: object) -> Decimal:
    """``F = reference / observed``; an observed zero stops the calculation."""
    reference_d = _dec(reference, field="reference")
    observed_d = _dec(observed, field="observed")
    if observed_d == 0:
        raise EngineError(
            "observed_zero", "مقدار مشاهده‌شدهٔ QC صفر است؛ ضریب تعریف نمی‌شود."
        )
    if reference_d <= 0:
        raise EngineError("reference_not_positive", "مقدار مرجع باید مثبت باشد.")
    return reference_d / observed_d


def interpolate_factor(points: list[tuple[Decimal, Decimal]], at: Decimal) -> Decimal:
    """Linear interpolation between two valid controls; extrapolation is forbidden."""
    ordered = sorted(points, key=lambda item: item[0])
    if len(ordered) < 2:
        raise EngineError("insufficient_controls", "درون‌یابی به دو QC معتبر نیاز دارد.")
    first_t, first_f = ordered[0]
    last_t, last_f = ordered[-1]
    if at < first_t or at > last_t:
        raise EngineError(
            "no_extrapolation",
            "زمان درخواست بیرون بازهٔ دو کنترل معتبر است؛ برون‌یابی ممنوع است.",
        )
    if last_t == first_t:
        raise EngineError("duplicate_timestamp", "زمان دو کنترل یکسان است.")
    return first_f + (last_f - first_f) * (at - first_t) / (last_t - first_t)


def subtract_blank(
    value: object,
    blank: object,
    *,
    device_already_applied: bool,
    unit_matches: bool = True,
) -> Decimal:
    """Subtract a method blank once; never when the instrument already did it (A08)."""
    if device_already_applied:
        raise EngineError(
            "double_blank_subtraction",
            "دستگاه قبلاً بلنک را اعمال کرده است؛ تفریق دوباره مجاز نیست.",
        )
    if not unit_matches:
        raise EngineError("unit_mismatch", "واحد بلنک و نمونه یکسان نیست.")
    return _dec(value, field="value") - _dec(blank, field="blank")


def apply_none(value: object) -> Decimal:
    return _dec(value, field="value")


ALLOWED_CONVERSIONS = tuple(choice.value for choice in ConversionType)


__all__ = [
    "ALLOWED_CONVERSIONS",
    "ConversionType",
    "apply_fixed_factor",
    "apply_none",
    "interpolate_factor",
    "qc_factor",
    "subtract_blank",
]
