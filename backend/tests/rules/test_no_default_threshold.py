"""FR-007 / T028 — the system carries no default acceptance threshold.

Every limit must come from a stored version; a zero, negative or missing limit is
refused by the database rather than accepted "for convenience".
"""
from __future__ import annotations

from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction
from django.db.models import NOT_PROVIDED

from apps.rules.models import CorrectionRuleVersion, QcRuleVersion

from ..fixtures.hypothetical_rules import build_qc_rule

pytestmark = pytest.mark.django_db


def test_limit_fields_have_no_default():
    for name in ("lower_limit", "upper_limit", "concentration_floor", "unit"):
        field = QcRuleVersion._meta.get_field(name)
        assert field.default is NOT_PROVIDED, name


def test_a_rule_without_any_limit_is_refused_by_the_database():
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            QcRuleVersion.objects.create(
                rule_set_code="CRM-NOLIMIT",
                version_number=1,
                qc_type="crm_recovery",
                comparison_basis="percent_of_certified",
                unit="%",
            )


def test_a_zero_or_negative_limit_is_refused():
    for value in (Decimal("0"), Decimal("-5")):
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                QcRuleVersion.objects.create(
                    rule_set_code=f"CRM-BAD-{value}",
                    version_number=1,
                    qc_type="crm_recovery",
                    comparison_basis="percent_of_certified",
                    unit="%",
                    upper_limit=value,
                )


def test_an_empty_unit_is_refused():
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            QcRuleVersion.objects.create(
                rule_set_code="CRM-NOUNIT",
                version_number=1,
                qc_type="crm_recovery",
                comparison_basis="percent_of_certified",
                unit="",
                upper_limit=Decimal("110"),
            )


def test_inverted_bounds_are_refused():
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            QcRuleVersion.objects.create(
                rule_set_code="CRM-INVERTED",
                version_number=1,
                qc_type="crm_recovery",
                comparison_basis="percent_of_certified",
                unit="%",
                lower_limit=Decimal("120"),
                upper_limit=Decimal("100"),
            )


def test_correction_rules_cannot_allow_extrapolation():
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            CorrectionRuleVersion.objects.create(
                rule_set_code="CORR-EXTRAPOLATE",
                version_number=1,
                correction_type="dilution_factor",
                unit="mg/L",
                allow_extrapolation=True,
            )


def test_the_stored_limit_is_the_only_source_of_truth():
    rule = build_qc_rule(rule_set_code="CRM-TRUTH", upper_limit="107.5")

    assert rule.upper_limit == Decimal("107.5")
    assert rule.lower_limit == Decimal("90")
