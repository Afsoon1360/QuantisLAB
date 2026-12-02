"""Formulas for each QC control kind (005 US6, spec v2.1 §7.6).

Only the formulas named in the specification exist here. A caller may not supply a
free formula (FR-012). Every function returns a :class:`decimal.Decimal` and raises
:class:`EngineError` for invalid input instead of producing inf/NaN or a fake zero.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Iterable

from django.db import models

from .errors import EngineError


class QcKind(models.TextChoices):
    RECOVERY = "recovery", "بازیابی (ICV/CCV/LCS/CRM)"
    BLANK = "blank", "بلنک (ICB/CCB/Method Blank)"
    SPIKE = "matrix_spike", "نمونهٔ افزوده (MS/MSD)"
    DUPLICATE = "duplicate", "تکرار (RPD)"
    RSD = "rsd", "پراکندگی قرائت‌ها (RSD)"


def _dec(value: object, *, field: str) -> Decimal:
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise EngineError("invalid_number", f"مقدار عددی نامعتبر برای {field}.") from exc
    if not number.is_finite():
        raise EngineError("invalid_number", f"مقدار نامتناهی برای {field} مجاز نیست.")
    return number


def recovery_percent(observed: object, reference: object) -> Decimal:
    """``100 × observed / reference``; a zero reference has no relative error."""
    observed_d = _dec(observed, field="observed")
    reference_d = _dec(reference, field="reference")
    if reference_d == 0:
        raise EngineError(
            "reference_zero", "مقدار مرجع صفر است؛ خطای نسبی تعریف نمی‌شود."
        )
    return Decimal(100) * observed_d / reference_d


def signed_bias_percent(observed: object, reference: object) -> Decimal:
    """``100 × (observed − reference) / reference``; the sign is meaningful."""
    observed_d = _dec(observed, field="observed")
    reference_d = _dec(reference, field="reference")
    if reference_d == 0:
        raise EngineError(
            "reference_zero", "مقدار مرجع صفر است؛ انحراف نسبی تعریف نمی‌شود."
        )
    return Decimal(100) * (observed_d - reference_d) / reference_d


def absolute_bias_percent(observed: object, reference: object) -> Decimal:
    return abs(signed_bias_percent(observed, reference))


def spike_recovery_percent(spiked: object, unspiked: object, added: object) -> Decimal:
    """``100 × (spiked − unspiked) / added`` for MS/MSD (spec §7.6)."""
    spiked_d = _dec(spiked, field="spiked")
    unspiked_d = _dec(unspiked, field="unspiked")
    added_d = _dec(added, field="added")
    if added_d == 0:
        raise EngineError("added_zero", "مقدار افزوده صفر است؛ بازیابی MS تعریف نمی‌شود.")
    if added_d < 0:
        raise EngineError("added_negative", "مقدار افزوده منفی مجاز نیست.")
    return Decimal(100) * (spiked_d - unspiked_d) / added_d


def relative_percent_difference(first: object, second: object) -> Decimal:
    """``RPD% = 200 × |A − B| / (|A| + |B|)`` for a duplicate pair."""
    a = _dec(first, field="A")
    b = _dec(second, field="B")
    denominator = abs(a) + abs(b)
    if denominator == 0:
        raise EngineError(
            "rpd_undefined", "هر دو مقدار تکرار صفر هستند؛ RPD تعریف نمی‌شود."
        )
    return Decimal(200) * abs(a - b) / denominator


def rsd_percent(values: Iterable[object]) -> Decimal:
    """Relative standard deviation of repeated readings, in percent."""
    numbers = [_dec(value, field="reading") for value in values]
    if len(numbers) < 2:
        raise EngineError("insufficient_readings", "RSD به حداقل دو قرائت نیاز دارد.")
    mean = sum(numbers) / Decimal(len(numbers))
    if mean == 0:
        raise EngineError("mean_zero", "میانگین صفر است؛ RSD تعریف نمی‌شود.")
    variance = sum((number - mean) ** 2 for number in numbers) / Decimal(
        len(numbers) - 1
    )
    if variance < 0:  # pragma: no cover - defensive
        raise EngineError("invalid_number", "واریانس منفی است.")
    std_dev = variance.sqrt()
    return Decimal(100) * std_dev / abs(mean)


def within_limits(
    value: Decimal, lower: Decimal | None = None, upper: Decimal | None = None
) -> bool:
    """True only inside the stored limits; a missing side is not a wildcard default."""
    if lower is not None and value < lower:
        return False
    if upper is not None and value > upper:
        return False
    return True


__all__ = [
    "QcKind",
    "absolute_bias_percent",
    "recovery_percent",
    "relative_percent_difference",
    "rsd_percent",
    "signed_bias_percent",
    "spike_recovery_percent",
    "within_limits",
]
