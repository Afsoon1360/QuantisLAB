"""US6 — each control kind uses its own formula and criterion (A06, A24)."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.engine.models import QcEvaluation
from apps.engine.qc import evaluate_control
from apps.engine.qc_kinds import (
    QcKind,
    recovery_percent,
    relative_percent_difference,
    rsd_percent,
    spike_recovery_percent,
)
from apps.rules.models import QcRuleVersion
from tests.fixtures.engine_data import make_file
from tests.fixtures.hypothetical_rules import build_qc_rule

pytestmark = pytest.mark.django_db


def test_recovery_formula_is_exact_decimal():
    assert recovery_percent("9.6", "10") == Decimal("96")


def test_matrix_spike_formula_matches_the_specification():
    assert spike_recovery_percent("12.0", "8.0", "4.0") == Decimal("100")


def test_duplicate_rpd_formula():
    value = relative_percent_difference("10.0", "9.0")

    assert round(float(value), 2) == 10.53


def test_rsd_needs_two_readings():
    value = rsd_percent(["10.0", "10.2"])

    assert round(float(value), 4) == 1.4002


def test_recovery_inside_the_rule_is_accepted():
    source = make_file()
    rule = build_qc_rule(
        status=QcRuleVersion.Status.APPROVED,
        element="Cu",
        lower_limit="90",
        upper_limit="110",
    )

    evaluation = evaluate_control(
        source_file=source,
        element="Cu",
        rule=rule,
        qc_kind=QcKind.RECOVERY,
        observed=Decimal("9.6"),
        reference=Decimal("10"),
        unit="mg/L",
    )

    assert evaluation.status == QcEvaluation.Status.ACCEPTED
    assert evaluation.value == Decimal("96")


def test_recovery_outside_the_rule_is_rejected_without_correction():
    source = make_file(name="reject.xlsx", sha="e" * 64)
    rule = build_qc_rule(
        status=QcRuleVersion.Status.APPROVED,
        rule_set_code="HYP-QC-STRICT",
        element="Cu",
        lower_limit="95",
        upper_limit="105",
    )

    evaluation = evaluate_control(
        source_file=source,
        element="Cu",
        rule=rule,
        qc_kind=QcKind.RECOVERY,
        observed=Decimal("9.0"),
        reference=Decimal("10"),
    )

    assert evaluation.status == QcEvaluation.Status.REJECTED
    assert evaluation.detail["note"].startswith("QC بیرون از حد")


def test_unit_mismatch_needs_review():
    source = make_file(name="unit.xlsx", sha="f" * 64)
    rule = build_qc_rule(
        status=QcRuleVersion.Status.APPROVED,
        element="Cu",
        unit="mg/L",
        comparison_basis="absolute_concentration",
        lower_limit=None,
        upper_limit="0.5",
    )

    evaluation = evaluate_control(
        source_file=source,
        element="Cu",
        rule=rule,
        qc_kind=QcKind.RECOVERY,
        observed=Decimal("9.6"),
        reference=Decimal("10"),
        unit="µg/L",
    )

    assert evaluation.status == QcEvaluation.Status.NEEDS_REVIEW
    assert evaluation.detail["reason"] == "unit_mismatch"


def test_blank_uses_its_own_absolute_criterion():
    source = make_file(name="blank.xlsx", sha="1" * 64)
    rule = build_qc_rule(
        status=QcRuleVersion.Status.APPROVED,
        rule_set_code="HYP-QC-BLANK",
        qc_type="crm_recovery",
        comparison_basis="absolute_concentration",
        element="Cu",
        unit="mg/L",
        lower_limit=None,
        upper_limit="0.5",
    )

    passing = evaluate_control(
        source_file=source,
        element="Cu",
        rule=rule,
        qc_kind=QcKind.BLANK,
        observed=Decimal("0.2"),
        unit="mg/L",
    )
    failing = evaluate_control(
        source_file=source,
        element="Cu",
        rule=rule,
        qc_kind=QcKind.BLANK,
        observed=Decimal("0.9"),
        unit="mg/L",
    )

    assert passing.status == QcEvaluation.Status.ACCEPTED
    assert failing.status == QcEvaluation.Status.REJECTED


def test_near_loq_criterion_comes_from_the_method():
    source = make_file(name="loq.xlsx", sha="2" * 64)
    rule = build_qc_rule(
        status=QcRuleVersion.Status.APPROVED,
        rule_set_code="HYP-QC-LOQ",
        element="Cu",
        lower_limit="90",
        upper_limit="110",
        concentration_floor="0.5",
        concentration_floor_limit="25",
    )

    evaluation = evaluate_control(
        source_file=source,
        element="Cu",
        rule=rule,
        qc_kind=QcKind.RECOVERY,
        observed=Decimal("0.2"),
        reference=Decimal("1.0"),
        concentration=Decimal("0.1"),
    )

    assert evaluation.criterion == Decimal("25")
    assert evaluation.value == Decimal("20")
    assert evaluation.status == QcEvaluation.Status.ACCEPTED
