"""A27 — with the correction mode ``off`` nothing is multiplied."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.engine.pipeline import process_file
from apps.rules.models import CorrectionRuleVersion, MethodVersion
from tests.fixtures.engine_data import accepted_qc, add_value, make_file
from tests.fixtures.hypothetical_rules import build_correction_rule, build_method

pytestmark = pytest.mark.django_db


def test_mode_off_keeps_the_raw_value_even_with_a_valid_factor():
    source = make_file()
    reading, measured = add_value(source, raw="8.00")
    method = build_method(
        status=MethodVersion.Status.APPROVED, execution_mode="off", is_hypothetical=False
    )
    build_correction_rule(
        method=method,
        correction_type="dilution_factor",
        status=CorrectionRuleVersion.Status.APPROVED,
        is_hypothetical=False,
        max_factor="5",
    )
    accepted_qc(source, observed="9.50", reference="10.00")

    process_file(source, method, dilution_factors={reading.pk: Decimal("2")})

    result = measured.result_values.get(method_version=method)
    assert result.official_value == Decimal("8.0000000000")
    assert result.proposed_value is None
    application = result.corrections.get()
    assert application.status == "refused"
