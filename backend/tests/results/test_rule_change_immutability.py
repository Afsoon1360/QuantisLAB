"""A31 — changing the rules later never rewrites an existing result."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.engine.pipeline import process_file
from apps.rules.models import CorrectionRuleVersion, MethodVersion
from tests.fixtures.engine_data import accepted_qc, add_value, make_file
from tests.fixtures.hypothetical_rules import build_correction_rule, build_method

pytestmark = pytest.mark.django_db


def test_new_method_version_creates_a_new_result_and_keeps_the_old_one():
    source = make_file()
    reading, measured = add_value(source, raw="8.00")
    first = build_method(
        method_code="ICP-REPRO",
        version_number=1,
        status=MethodVersion.Status.APPROVED,
        execution_mode="approved_auto",
        is_hypothetical=False,
    )
    first_rule = build_correction_rule(
        method=first,
        rule_set_code="ICP-REPRO-CORR",
        version_number=1,
        correction_type="dilution_factor",
        status=CorrectionRuleVersion.Status.APPROVED,
        is_hypothetical=False,
        max_factor="5",
    )

    accepted_qc(source, observed="9.60", reference="10.00")
    process_file(source, first, dilution_factors={reading.pk: Decimal("2")})
    original = measured.result_values.get(method_version=first)
    original_value = original.official_value

    second = build_method(
        method_code="ICP-REPRO",
        version_number=2,
        status=MethodVersion.Status.APPROVED,
        execution_mode="approved_auto",
        is_hypothetical=False,
    )
    build_correction_rule(
        method=second,
        rule_set_code="ICP-REPRO-CORR",
        version_number=2,
        correction_type="dilution_factor",
        status=CorrectionRuleVersion.Status.APPROVED,
        is_hypothetical=False,
        max_factor="5",
    )

    process_file(source, second, dilution_factors={reading.pk: Decimal("3")})

    original.refresh_from_db()
    newer = measured.result_values.get(method_version=second)
    assert original.official_value == original_value == Decimal("16.0000000000")
    assert newer.official_value == Decimal("24.0000000000")
    assert first_rule.version_number == 1
