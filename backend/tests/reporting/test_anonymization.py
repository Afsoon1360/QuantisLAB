"""A25 — customer output never carries personal identifiers; internal keeps them."""
from __future__ import annotations

import pytest

from apps.reporting.models import AnonymizationRule
from apps.reporting.services import anonymize_text

pytestmark = pytest.mark.django_db


def test_phone_and_national_id_are_removed_for_the_customer():
    text = "تماس 09121234567 و کد ملی 1234567890"

    cleaned = anonymize_text(text, profile="customer")

    assert "09121234567" not in cleaned
    assert "1234567890" not in cleaned
    assert cleaned.count("[حذف]") == 2


def test_internal_output_keeps_the_original_text():
    text = "تماس 09121234567"

    assert anonymize_text(text, profile="internal") == text


def test_a_configured_rule_replaces_a_name():
    AnonymizationRule.objects.create(
        field_name="شرکت نمونه", action=AnonymizationRule.Action.REPLACE, replacement="مشتری"
    )

    cleaned = anonymize_text("نام مشتری: شرکت نمونه", profile="customer")

    assert "شرکت نمونه" not in cleaned
    assert cleaned == "نام مشتری: مشتری"
