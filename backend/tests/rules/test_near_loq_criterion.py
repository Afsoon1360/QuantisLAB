"""A24 — near the LOQ the method's own concentration criterion applies, not a constant."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.rules import services

from ..fixtures.hypothetical_rules import build_qc_rule

pytestmark = pytest.mark.django_db


def _rule(**kwargs):
    defaults = dict(
        qc_type="near_loq",
        comparison_basis="percent_rsd",
        unit="%",
        lower_limit=None,
        upper_limit="15",
        concentration_floor="0.5",
        concentration_floor_limit="25",
    )
    defaults.update(kwargs)
    return build_qc_rule(**defaults)


def test_below_the_floor_the_method_criterion_is_used():
    rule = _rule()

    assert services.criterion_limit(rule, Decimal("0.10")) == Decimal("25")


def test_above_the_floor_the_general_limit_applies():
    rule = _rule()

    assert services.criterion_limit(rule, Decimal("2.00")) == Decimal("15")


def test_missing_near_loq_criterion_is_unknown_not_a_default():
    rule = _rule(concentration_floor_limit=None)

    with pytest.raises(services.RulesError) as excinfo:
        services.criterion_limit(rule, Decimal("0.10"))

    assert excinfo.value.code == "criterion_missing"


def test_without_a_concentration_the_general_limit_is_used():
    rule = _rule()

    assert services.criterion_limit(rule, None) == Decimal("15")


def test_evaluation_reports_review_without_changing_the_value():
    rule = _rule()

    verdict = services.assert_within_rule(rule, Decimal("30"), Decimal("0.10"))

    assert verdict["passed"] is False
    assert verdict["verdict"] == "review"
    assert verdict["limit"] == "25"
    assert verdict["observed"] == "30"
