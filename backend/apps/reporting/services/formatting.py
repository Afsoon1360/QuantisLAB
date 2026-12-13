"""Display formatting for report cells (015 US2/US3).

Formatting never touches a stored value: it returns a rounded copy for display and,
only when an approved policy says so, a ``<`` or ``>`` qualifier. A negative value
and a zero value are never converted to another number (FR-003, SC-001/SC-002).
"""
from __future__ import annotations

from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal

from apps.rules.limits import (
    LIMIT_ABOVE,
    LIMIT_BELOW,
    limit_for,
    limit_status,
    number_policy_for,
    policy_for,
)
from apps.rules.models import MeasurementLimit, MethodVersion

_ROUNDING = {"half_up": ROUND_HALF_UP, "half_even": ROUND_HALF_EVEN}


def plain(value: Decimal) -> str:
    """A decimal without an exponent and without needless trailing zeros."""
    text = format(value.normalize(), "f")
    return text


def round_significant(
    value: Decimal, digits: int, *, mode: str = "half_up"
) -> Decimal:
    """Round a copy to ``digits`` significant digits; the input is not modified."""
    if value == 0:
        return Decimal(0)
    quantum = Decimal(1).scaleb(value.copy_abs().adjusted() - digits + 1)
    return value.quantize(quantum, rounding=_ROUNDING.get(mode, ROUND_HALF_UP))


def format_result(
    value: Decimal | None, *, method: MethodVersion, element: str
) -> dict:
    """The display form of one reported value: text, qualifier and flags.

    ``value`` itself is never changed or replaced; the caller keeps storing it.
    """
    policy = policy_for(method)
    number_policy = number_policy_for(method, element)
    low = limit_for(method, element, MeasurementLimit.Kind.LOW_REPORT)
    high = limit_for(method, element, MeasurementLimit.Kind.HIGH_LINEAR)
    status = limit_status(value, method, element)

    display = {
        "value": None if value is None else str(value),
        "text": "",
        "number": None,
        "qualifier": "",
        "limit_status": status,
        "negative": False,
        "needs_dilution": False,
        "significant_digits": None,
        "uncertainty_text": "",
    }
    if value is None:
        return display

    if number_policy is not None:
        display["significant_digits"] = number_policy.significant_digits
        display["uncertainty_text"] = number_policy.uncertainty_text
        shown = round_significant(
            value,
            number_policy.significant_digits,
            mode=number_policy.rounding_mode,
        )
    else:
        shown = value

    display["negative"] = value < 0
    under_style = policy.under_limit_style if policy else "undefined"
    over_style = policy.over_limit_style if policy else "undefined"
    negative_style = policy.negative_behavior if policy else "undefined"
    zero_style = policy.zero_behavior if policy else "undefined"

    if value < 0 and negative_style == "report_raw":
        # Raw negative value with an explicit flag: never a silent zero.
        display["number"] = shown
        display["text"] = plain(shown)
        return display

    if value == 0 and zero_style == "less_than_limit" and low is not None:
        display["qualifier"] = "<"
        display["text"] = f"<{plain(low.value)}"
        return display

    if status == LIMIT_BELOW and under_style == "less_than_limit" and low is not None:
        display["qualifier"] = "<"
        display["text"] = f"<{plain(low.value)}"
        return display

    if status == LIMIT_ABOVE:
        if over_style == "greater_than_limit" and high is not None:
            display["qualifier"] = ">"
            display["text"] = f">{plain(high.value)}"
            return display
        if over_style == "review_only":
            # FR-004: no ``>`` mark; the row asks for dilution or a new reading.
            display["needs_dilution"] = True

    display["number"] = shown
    display["text"] = plain(shown)
    return display


__all__ = ["format_result", "plain", "round_significant"]
