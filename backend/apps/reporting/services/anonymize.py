"""Prepare a shareable text: personal identifiers never reach customer output (A25)."""
from __future__ import annotations

import re

from ..models import AnonymizationRule, ReportVersion

DEFAULT_REPLACEMENT = "[حذف]"

_PATTERNS = (
    re.compile(r"\b09\d{9}\b"),          # mobile numbers
    re.compile(r"\b0\d{2,3}[- ]?\d{7,8}\b"),  # landline numbers
    re.compile(r"\b\d{10}\b"),           # national id shaped values
    re.compile(r"[A-Za-z]:\\\\[^\s]+"),  # local Windows paths
)


def anonymize_text(text: str, *, profile: str = ReportVersion.Kind.CUSTOMER) -> str:
    """Replace identifier-shaped values; internal output keeps the original text."""
    if not text:
        return text
    if profile != ReportVersion.Kind.CUSTOMER:
        return text
    cleaned = text
    for pattern in _PATTERNS:
        cleaned = pattern.sub(DEFAULT_REPLACEMENT, cleaned)
    for rule in AnonymizationRule.objects.all():
        if rule.action == AnonymizationRule.Action.DROP:
            cleaned = cleaned.replace(rule.field_name, "")
        else:
            cleaned = cleaned.replace(rule.field_name, rule.replacement)
    return cleaned


def customer_note(text: str) -> str:
    return anonymize_text(text, profile=ReportVersion.Kind.CUSTOMER)


__all__ = ["anonymize_text", "customer_note"]
