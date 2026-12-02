"""A30 — invalid QC input stops the calculation without inventing a number."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.engine.pipeline import process_file
from apps.rules.models import CorrectionRuleVersion, MethodVersion
from tests.fixtures.engine_data import add_value, make_file
from tests.fixtures.hypothetical_rules import build_correction_rule, build_method

pytestmark = pytest.mark.django_db


def test_zero_observed_qc_yields_needs_review_and_keeps_the_raw_value():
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

    process_file(
        source,
        method,
        qc_observations={"Cu": {"reference": Decimal("10"), "observed": Decimal("0")}},
    )

    result = measured.result_values.get(method_version=method)
    assert result.status == "needs_review"
    assert result.official_value == Decimal("8.0000000000")
    assert result.proposed_value is None
    application = result.corrections.get()
    assert application.status == "refused"
    assert application.reason == "observed_zero"
