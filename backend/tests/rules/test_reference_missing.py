"""A04 — no certified reference value means "unknown", never an acceptance."""
from __future__ import annotations

from datetime import date, timedelta

import pytest

from apps.rules import services

from ..fixtures.hypothetical_rules import add_reference_value, build_reference_material

pytestmark = pytest.mark.django_db


def test_missing_element_value_is_reference_missing():
    material = build_reference_material()
    add_reference_value(material, element="Cu")

    status = services.qc_reference_status(material, "Al")

    assert status["status"] == "reference_missing"
    assert status["verdict"] == "reference_missing"
    assert status["auto_correction_allowed"] is False


def test_present_value_is_reported_with_its_unit():
    material = build_reference_material()
    add_reference_value(material, element="Cu", certified_value="1.00", unit="mg/L")

    status = services.qc_reference_status(material, "Cu")

    assert status["status"] == "ok"
    assert status["certified_value"] == "1.0000000000"
    assert status["unit"] == "mg/L"
    assert status["auto_correction_allowed"] is False


def test_expired_reference_value_is_not_used():
    material = build_reference_material()
    yesterday = date.today() - timedelta(days=1)
    add_reference_value(material, element="Cu")
    material.values.filter(element="Cu").update(valid_to=yesterday)

    assert services.reference_value_for(material, "Cu") is None
    assert services.qc_reference_status(material, "Cu")["status"] == "reference_missing"


def test_expired_material_is_not_used():
    yesterday = date.today() - timedelta(days=1)
    material = build_reference_material(valid_to=yesterday)
    add_reference_value(material, element="Cu")

    assert services.qc_reference_status(material, "Cu")["status"] == "reference_missing"
