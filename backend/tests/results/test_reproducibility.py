"""A13 — the same file and method version always reproduce the same numbers."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.engine.models import ResultValue
from apps.engine.pipeline import process_file
from apps.rules.models import CorrectionRuleVersion, MethodVersion
from tests.fixtures.engine_data import add_value, make_file
from tests.fixtures.hypothetical_rules import build_correction_rule, build_method

pytestmark = pytest.mark.django_db


def test_reprocessing_the_same_file_does_not_duplicate_or_change_values():
    source = make_file()
    first_reading, first_value = add_value(source, raw="8.00", row=2)
    second_reading, second_value = add_value(source, element="Zn", raw="1.20", row=3)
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
        dilution_factors={first_reading.pk: Decimal("2"), second_reading.pk: Decimal("2")},
    )
    stored = {
        row.element: (row.raw_value, row.official_value, row.proposed_value)
        for row in ResultValue.objects.filter(source_file=source)
    }

    summary = process_file(
        source,
        method,
        dilution_factors={first_reading.pk: Decimal("2"), second_reading.pk: Decimal("2")},
    )

    again = {
        row.element: (row.raw_value, row.official_value, row.proposed_value)
        for row in ResultValue.objects.filter(source_file=source)
    }
    assert stored == again
    assert ResultValue.objects.filter(source_file=source).count() == 2
    assert summary["existing"] == 2
