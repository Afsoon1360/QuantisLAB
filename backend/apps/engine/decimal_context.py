"""Decimal context for the calculation engine (005 FR-005).

Calculations run with a fixed precision; rounding is a *reporting* concern and is
never applied between steps.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP, localcontext
from decimal import getcontext

PRECISION = 28
ROUNDING = ROUND_HALF_UP


def configure() -> None:
    """Set the process-wide decimal precision used by the engine."""
    context = getcontext()
    context.prec = PRECISION
    context.rounding = ROUNDING


def report_value(value: Decimal | None, digits: int | None) -> Decimal | None:
    """Round only for display/export; the stored value keeps full precision."""
    if value is None:
        return None
    if digits is None:
        return value
    if digits < 0:
        raise ValueError("digits must not be negative")
    with localcontext() as ctx:
        ctx.prec = PRECISION
        quantizer = Decimal(1).scaleb(-digits)
        return value.quantize(quantizer, rounding=ROUNDING)


__all__ = ["PRECISION", "ROUNDING", "configure", "report_value"]
