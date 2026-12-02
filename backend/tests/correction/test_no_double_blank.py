"""A08 — a blank the instrument already subtracted is never subtracted twice."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.engine.corrections import subtract_blank
from apps.engine.errors import EngineError
from apps.engine.pipeline import process_file
from apps.rules.models import CorrectionRuleVersion, MethodVersion
from tests.fixtures.engine_data import add_value, make_file
from tests.fixtures.hypothetical_rules import build_correction_rule, build_method

pytestmark = pytest.mark.django_db


def test_subtract_blank_refuses_when_the_device_did_it_already():
    with pytest.raises(EngineError) as excinfo:
        subtract_blank("9.8", "0.2", device_already_applied=True)

    assert excinfo.value.code == "double_blank_subtraction"


def test_pipeline_refuses_blank_subtraction_without_known_device_state():
    source = make_file()
    reading, measured = add_value(source, raw="9.80")
    method = build_method(
        status=MethodVersion.Status.APPROVED,
        execution_mode="approved_auto",
        is_hypothetical=False,
    )
    build_correction_rule(
        method=method,
        correction_type="blank_subtraction",
        status=CorrectionRuleVersion.Status.APPROVED,
        is_hypothetical=False,
        unit="mg/L",
    )

    process_file(
        source,
        method,
        qc_observations={"Cu": {"blank": Decimal("0.20")}},
        device_applied_blank=None,
    )

    result = measured.result_values.get(method_version=method)
    assert result.status == "needs_review"
    assert result.official_value == Decimal("9.8000000000")
    assert result.corrections.get().reason == "device_blank_state_unknown"
