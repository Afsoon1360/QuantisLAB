"""Roles on the lab API: admin for instruments, operator for runs (010 T012–T016)."""
from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from tests.accounts.helpers import make_user
from tests.labconfig.helpers import make_instrument, make_test_type

pytestmark = pytest.mark.django_db


def _client(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def test_operator_cannot_create_an_instrument():
    operator = make_user("lab-op", role="operator")

    response = _client(operator).post(
        "/api/lab/instruments/", {"name": "دستگاه", "model": "M-1"}, format="json"
    )

    assert response.status_code == 403


def test_admin_creates_an_instrument_and_marks_it_not_ready():
    admin = make_user("lab-admin-api", role="admin")

    response = _client(admin).post(
        "/api/lab/instruments/", {"name": "دستگاه API", "model": "API-1"}, format="json"
    )

    assert response.status_code == 201
    body = response.json()
    assert body["has_tested_importer"] is False
    assert body["ready_for_import"] is False


def test_marking_import_ready_without_evidence_returns_a_code():
    admin = make_user("lab-admin-api2", role="admin")
    instrument = make_instrument(name="API-2", model="API-2")

    response = _client(admin).post(
        f"/api/lab/instruments/{instrument.pk}/importer-tested/", {"tested": True}, format="json"
    )

    assert response.status_code == 409
    assert response.json()["code"] == "evidence_required"


def test_operator_can_create_a_run_for_an_active_instrument():
    operator = make_user("lab-op-run", role="operator")
    instrument = make_instrument(name="API-3", model="API-3")
    test_type = make_test_type(code="API")

    response = _client(operator).post(
        "/api/lab/runs/",
        {
            "instrument": instrument.pk,
            "test_type": test_type.pk,
            "run_at": "2026-11-22T09:00:00+03:30",
        },
        format="json",
    )

    assert response.status_code == 201
    assert response.json()["status"] == "planned"


def test_a_run_on_an_inactive_instrument_returns_instrument_inactive():
    operator = make_user("lab-op-run2", role="operator")
    instrument = make_instrument(name="API-4", model="API-4", active=False)
    test_type = make_test_type(code="API2")

    response = _client(operator).post(
        "/api/lab/runs/",
        {
            "instrument": instrument.pk,
            "test_type": test_type.pk,
            "run_at": "2026-11-22T09:00:00+03:30",
        },
        format="json",
    )

    assert response.status_code == 409
    assert response.json()["code"] == "instrument_inactive"
