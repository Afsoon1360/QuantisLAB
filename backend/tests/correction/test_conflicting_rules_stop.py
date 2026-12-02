"""A32 — two approved correction rules in one domain stop the calculation."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.engine.pipeline import process_file
from apps.rules.models import CorrectionRuleVersion, MethodVersion
from tests.fixtures.engine_data import accepted_qc, add_value, make_file
from tests.fixtures.hypothetical_rules import build_correction_rule, build_method

pytestmark = pytest.mark.django_db


def test_conflicting_rules_refuse_automatic_application():
    source = make_file()
    reading, measured = add_value(source, raw="8.00")
    method = build_method(
        status=MethodVersion.Status.APPROVED,
        execution_mode="approved_auto",
        is_hypothetical=False,
    )
    for code, max_factor in (("HYP-CORR-A", "5"), ("HYP-CORR-B", "9")):
        build_correction_rule(
            method=method,
            rule_set_code=code,
            correction_type="dilution_factor",
            status=CorrectionRuleVersion.Status.APPROVED,
            is_hypothetical=False,
            max_factor=max_factor,
        )
    accepted_qc(source, observed="9.60", reference="10.00")

    process_file(source, method, dilution_factors={reading.pk: Decimal("2")})

    result = measured.result_values.get(method_version=method)
    assert result.status == "needs_review"
    assert result.official_value == Decimal("8.0000000000")
    assert "no_conflict" in result.corrections.get().reason
