"""A10 — a value above the linear range is referred for dilution, not corrected."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.engine.pipeline import process_file
from apps.rules.models import CorrectionRuleVersion, MethodVersion
from tests.fixtures.engine_data import accepted_qc, add_value, make_file
from tests.fixtures.hypothetical_rules import build_correction_rule, build_method

pytestmark = pytest.mark.django_db


def test_out_of_range_value_keeps_raw_and_requires_retest():
    source = make_file()
    reading, measured = add_value(source, raw="25.00")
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
    accepted_qc(source, observed="9.60", reference="10.00")

    summary = process_file(
        source,
        method,
        linear_upper={"Cu": Decimal("20")},
        dilution_factors={reading.pk: Decimal("2")},
    )

    result = measured.result_values.get(method_version=method)
    assert result.status == "retest_or_dilution_required"
    assert result.official_value == Decimal("25.0000000000")
    assert measured.numeric_value == Decimal("25.0000000000")
    assert summary["retest_required"] == 1
