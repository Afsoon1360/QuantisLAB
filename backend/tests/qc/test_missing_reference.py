"""A04 — a missing reference value leaves the QC unknown, never accepted."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.engine.models import QcEvaluation
from apps.engine.qc import evaluate_control
from apps.engine.qc_kinds import QcKind
from apps.rules.models import QcRuleVersion
from tests.fixtures.engine_data import make_file
from tests.fixtures.hypothetical_rules import build_qc_rule

pytestmark = pytest.mark.django_db


def test_missing_reference_means_unknown():
    source = make_file()
    rule = build_qc_rule(status=QcRuleVersion.Status.APPROVED, element="Cu")

    evaluation = evaluate_control(
        source_file=source,
        element="Cu",
        rule=rule,
        qc_kind=QcKind.RECOVERY,
        observed=Decimal("9.6"),
        reference=None,
    )

    assert evaluation.status == QcEvaluation.Status.UNKNOWN
    assert evaluation.detail["reason"] == "reference_missing"
    assert evaluation.value is None


def test_a_missing_rule_is_undefined_not_guessed():
    source = make_file(name="no-rule.xlsx", sha="c" * 64)

    evaluation = evaluate_control(
        source_file=source,
        element="Cu",
        rule=None,
        observed=Decimal("9.6"),
        reference=Decimal("10"),
    )

    assert evaluation.status == QcEvaluation.Status.UNDEFINED_RULE


def test_an_unapproved_rule_is_undefined():
    source = make_file(name="draft-rule.xlsx", sha="d" * 64)
    rule = build_qc_rule(status=QcRuleVersion.Status.DRAFT, element="Cu")

    evaluation = evaluate_control(
        source_file=source,
        element="Cu",
        rule=rule,
        observed=Decimal("9.6"),
        reference=Decimal("10"),
    )

    assert evaluation.status == QcEvaluation.Status.UNDEFINED_RULE
