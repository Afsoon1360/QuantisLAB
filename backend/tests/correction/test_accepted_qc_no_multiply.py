"""A05 — accepting a QC value never multiplies the sample result (FR-001, SC-001)."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.engine.pipeline import process_file
from apps.rules.models import CorrectionRuleVersion, MethodVersion
from tests.fixtures.engine_data import accepted_qc, add_value, make_file
from tests.fixtures.hypothetical_rules import build_correction_rule, build_method

pytestmark = pytest.mark.django_db


def test_accepted_qc_does_not_change_the_official_value():
    source = make_file()
    reading, measured = add_value(source, raw="9.80")
    method = build_method(
        status=MethodVersion.Status.APPROVED, execution_mode="off", is_hypothetical=False
    )
    build_correction_rule(
        method=method,
        rule_set_code="HYP-QC-FACTOR",
        correction_type="dilution_factor",
        status=CorrectionRuleVersion.Status.APPROVED,
        is_hypothetical=False,
        max_factor="5",
    )
    accepted_qc(source, observed="9.60", reference="10.00")

    process_file(source, method)

    result = measured.result_values.get(method_version=method)
    assert result.official_value == Decimal("9.8000000000")
    assert result.execution_mode == "off"
    assert result.proposed_value is None
    assert result.status == "ok"
