"""An empty database shows zeros and no invented chart point (014 FR-003, T007)."""
from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from tests.accounts.helpers import make_user

pytestmark = pytest.mark.django_db


def _get(path: str):
    client = APIClient()
    client.force_authenticate(user=make_user("empty-dashboard"))
    return client.get(path)


def test_summary_is_all_zero_without_data():
    payload = _get("/api/dashboard/summary/").json()

    assert all(card["value"] == 0 for card in payload["cards"])
    assert all(value == 0 for value in payload["counts"].values())
    assert all(value == 0 for value in payload["pending"].values())


def test_pending_queues_are_empty_lists():
    payload = _get("/api/dashboard/pending/").json()

    assert [queue["count"] for queue in payload["queues"]] == [0, 0, 0]
    assert all(queue["items"] == [] for queue in payload["queues"])


def test_qc_trend_returns_no_point_without_evaluations():
    payload = _get("/api/dashboard/qc-trend/?element=Cu").json()

    assert payload["elements"] == []
    assert payload["count"] == 0
    assert payload["points"] == []


def test_qc_evaluation_list_is_empty_without_data():
    payload = _get("/api/dashboard/qc-evaluations/").json()

    assert payload["count"] == 0
    assert payload["evaluations"] == []
