"""A28 — ``preview`` shows a proposal but never touches the official value."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.engine.pipeline import process_file
from apps.rules.models import CorrectionRuleVersion, MethodVersion
from tests.fixtures.engine_data import accepted_qc, add_value, make_file
from tests.fixtures.hypothetical_rules import build_correction_rule, build_method

pytestmark = pytest.mark.django_db


def test_preview_stores_proposal_and_keeps_official_value():
    source = make_file()
    reading, measured = add_value(source, raw="9.80")
    method = build_method(
        status=MethodVersion.Status.APPROVED, execution_mode="preview", is_hypothetical=False
    )
    build_correction_rule(
        method=method,
        correction_type="dilution_factor",
        status=CorrectionRuleVersion.Status.APPROVED,
        is_hypothetical=False,
        max_factor="5",
    )
    accepted_qc(source, observed="9.60", reference="10.00")

    process_file(source, method, dilution_factors={reading.pk: Decimal("2")})

    result = measured.result_values.get(method_version=method)
    assert result.official_value == Decimal("9.8000000000")
    assert result.proposed_value == Decimal("19.6000000000")
    assert result.execution_mode == "preview"
