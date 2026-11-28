"""Semantic classification of a single spreadsheet cell value.

Spec v2.1 §2.1 / §6.2 and acceptance case A23 require that zero, negative, text,
blank, and "<" / ">" values keep distinct meanings and are never coerced to a number
or to zero. This module therefore returns a *state* together with an optional numeric
value; callers must never treat ``numeric_value`` as a valid measurement unless the
state says so.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

NUMERIC = "numeric"
ZERO = "zero"
NEGATIVE = "negative"
TEXT = "text"
EMPTY = "empty"
LESS_THAN = "less_than"
GREATER_THAN = "greater_than"
PARSE_ERROR = "parse_error"

VALUE_STATES = (
    NUMERIC,
    ZERO,
    NEGATIVE,
    TEXT,
    EMPTY,
    LESS_THAN,
    GREATER_THAN,
    PARSE_ERROR,
)

# States whose numeric value represents the reported result of a measurement.
MEASUREMENT_STATES = (NUMERIC, ZERO, NEGATIVE)

_MINUS_TRANSLATION = str.maketrans({"\u2212": "-", "\u2013": "-", "\u2014": "-"})


@dataclass(frozen=True)
class ClassifiedValue:
    """One source cell, classified without losing its original text."""

    raw_text: str
    numeric_value: Decimal | None
    value_state: str

    def __post_init__(self) -> None:
        if self.value_state not in VALUE_STATES:
            raise ValueError(f"unknown value_state: {self.value_state!r}")


def _as_decimal(text: str) -> Decimal | None:
    try:
        return Decimal(text.translate(_MINUS_TRANSLATION))
    except (InvalidOperation, ValueError):
        return None


def _from_decimal(raw_text: str, value: Decimal) -> ClassifiedValue:
    if value == 0:
        state = ZERO
    elif value < 0:
        state = NEGATIVE
    else:
        state = NUMERIC
    return ClassifiedValue(raw_text=raw_text, numeric_value=value, value_state=state)


def classify_value(raw: Any) -> ClassifiedValue:
    """Classify a cell value while preserving its exact original text."""
    if raw is None:
        return ClassifiedValue(raw_text="", numeric_value=None, value_state=EMPTY)
    if isinstance(raw, bool):
        return ClassifiedValue(raw_text=str(raw), numeric_value=None, value_state=TEXT)
    if isinstance(raw, (int, float, Decimal)):
        value = Decimal(str(raw))
        if value.is_nan() or value.is_infinite():
            return ClassifiedValue(
                raw_text=str(raw), numeric_value=None, value_state=PARSE_ERROR
            )
        return _from_decimal(str(raw), value)

    text = str(raw).strip()
    if text == "":
        return ClassifiedValue(raw_text="", numeric_value=None, value_state=EMPTY)

    direct = _as_decimal(text)
    if direct is not None and not (direct.is_nan() or direct.is_infinite()):
        return _from_decimal(text, direct)

    if text[0] in "<>":
        bound = _as_decimal(text[1:].strip())
        if bound is not None:
            state = LESS_THAN if text[0] == "<" else GREATER_THAN
            return ClassifiedValue(raw_text=text, numeric_value=bound, value_state=state)
        return ClassifiedValue(raw_text=text, numeric_value=None, value_state=PARSE_ERROR)

    # Looks like a (broken) number, e.g. "1.2.3" or "5,9*": keep it as a parse error
    # rather than quietly turning it into text or zero.
    if text[0].isdigit() or text[0] in "+-.":
        return ClassifiedValue(raw_text=text, numeric_value=None, value_state=PARSE_ERROR)

    return ClassifiedValue(raw_text=text, numeric_value=None, value_state=TEXT)
