"""A29 — ``approved_auto`` applies a factor only when every guard passes."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.engine.pipeline import process_file
from apps.rules.models import CorrectionRuleVersion, MethodVersion
from tests.fixtures.engine_data import accepted_qc, add_value, make_file
from tests.fixtures.hypothetical_rules import build_correction_rule, build_method

pytestmark = pytest.mark.django_db


def test_approved_auto_applies_the_factor_and_writes_a_trace():
    source = make_file()
    reading, measured = add_value(source, raw="8.00")
    method = build_method(
        status=MethodVersion.Status.APPROVED,
        execution_mode="approved_auto",
        is_hypothetical=False,
    )
    build_correction_rule(
        method=method,
        correction_type="dilution_factor",
        status=CorrectionRuleVersion.Status.APPROVED,
        is_hypothetical=False,
        max_factor="5",
    )
    accepted_qc(source, observed="9.50", reference="10.00")

    summary = process_file(
        source, method, dilution_factors={reading.pk: Decimal("2")}
    )

    result = measured.result_values.get(method_version=method)
    assert result.official_value == Decimal("16.0000000000")
    assert summary["applied"] == 1
    application = result.corrections.get()
    assert application.status == "applied"
    assert application.factor == Decimal("2")
    labels = list(result.traces.values_list("label", flat=True))
    assert labels == ["raw_value", "execution_mode", "correction", "official_value"]


def test_approved_auto_without_accepted_qc_refuses_to_change_the_value():
    source = make_file(name="synthetic-no-qc.xlsx", sha="b" * 64)
    reading, measured = add_value(source, raw="8.00")
    method = build_method(
        method_code="HYP-METHOD-2",
        status=MethodVersion.Status.APPROVED,
        execution_mode="approved_auto",
        is_hypothetical=False,
    )
    build_correction_rule(
        method=method,
        rule_set_code="HYP-QC-FACTOR-2",
        correction_type="dilution_factor",
        status=CorrectionRuleVersion.Status.APPROVED,
        is_hypothetical=False,
        max_factor="5",
    )

    process_file(source, method, dilution_factors={reading.pk: Decimal("2")})

    result = measured.result_values.get(method_version=method)
    assert result.official_value == Decimal("8.0000000000")
    assert result.status == ResultNeedsReview
    assert "qc_accepted" in result.corrections.get().reason


ResultNeedsReview = "needs_review"
