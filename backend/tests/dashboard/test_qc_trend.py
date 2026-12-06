"""QC trend is drawn only from recorded evaluations (014 FR-004, T012)."""
from __future__ import annotations

from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from tests.accounts.helpers import make_user
from tests.dashboard.fixtures import accepted_qc, file_with_approved_mapping, rejected_qc

pytestmark = pytest.mark.django_db


def _client() -> APIClient:
    client = APIClient()
    client.force_authenticate(user=make_user("trend-operator"))
    return client


def test_trend_of_an_element_with_qc_returns_its_points():
    source = file_with_approved_mapping("trendfile")
    accepted_qc(source, element="Cu", observed="9.60", reference="10.00")
    rejected_qc(source, element="Cu")

    payload = _client().get("/api/dashboard/qc-trend/?element=Cu").json()

    assert payload["count"] == 2
    assert {point["status"] for point in payload["points"]} == {"accepted", "rejected"}
    assert {Decimal(point["value"]) for point in payload["points"]} == {Decimal("96"), Decimal("70")}
    assert "Cu" in payload["elements"]
    assert all(point["created_at"] for point in payload["points"])


def test_trend_of_an_element_without_qc_is_empty():
    source = file_with_approved_mapping("trendempty")
    accepted_qc(source, element="Cu")

    payload = _client().get("/api/dashboard/qc-trend/?element=Pb").json()

    assert payload["element"] == "Pb"
    assert payload["count"] == 0
    assert payload["points"] == []
    assert payload["elements"] == ["Cu"]


def test_trend_without_an_element_returns_no_points():
    source = file_with_approved_mapping("trendnone")
    accepted_qc(source, element="Cu")

    payload = _client().get("/api/dashboard/qc-trend/").json()

    assert payload["element"] is None
    assert payload["points"] == []
    assert payload["elements"] == ["Cu"]


def test_qc_list_can_filter_by_element_and_status():
    source = file_with_approved_mapping("trendlist")
    accepted_qc(source, element="Cu")
    rejected_qc(source, element="Zn")

    payload = _client().get("/api/dashboard/qc-evaluations/?element=Zn&status=rejected").json()

    assert payload["count"] == 1
    assert payload["evaluations"][0]["element"] == "Zn"
    assert payload["evaluations"][0]["status_label"] == "رد"
