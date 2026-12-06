"""013 US3 / A19 — a manual change needs a reason, a role and a fresh version."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.accounts.models import SecurityEvent
from apps.reporting.models import ResultVersion
from tests.accounts.helpers import auth_client, make_user
from tests.fixtures.review_data import make_review_run

pytestmark = pytest.mark.django_db


def _url(data, result) -> str:
    return f"/api/reporting/results/{result.pk}/review/"


def test_change_without_reason_is_refused():
    data = make_review_run()
    response = auth_client(make_user("rev-tm", role="technical_manager")).post(
        _url(data, data.accepted),
        {"value": "9.90", "reason": "   "},
        format="json",
    )

    assert response.status_code == 400
    assert response.json()["code"] == "reason_required"
    assert data.accepted.versions.count() == 1


def test_change_with_reason_creates_a_new_draft_version():
    data = make_review_run()
    response = auth_client(make_user("rev-tm2", role="technical_manager")).post(
        _url(data, data.accepted),
        {"value": "9.87", "unit": "mg/L", "reason": "بازبینی دستی پس از کنترل QC"},
        format="json",
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["version_no"] == 2
    assert payload["status"] == ResultVersion.Status.DRAFT
    created = data.accepted.versions.get(version_no=2)
    assert created.supersedes_id == data.accepted.versions.get(version_no=1).pk
    assert created.reason.startswith("بازبینی")
    assert created.actor_id is not None


def test_a_manual_change_never_touches_the_raw_value():
    data = make_review_run()
    before = data.accepted.raw_value

    auth_client(make_user("rev-tm3", role="technical_manager")).post(
        _url(data, data.accepted),
        {"value": "1.23", "reason": "اصلاح پس از بازبینی"},
        format="json",
    )

    data.accepted.refresh_from_db()
    assert data.accepted.raw_value == before == Decimal("9.8000000000")
    assert data.accepted.official_value == Decimal("9.8000000000")


def test_operator_cannot_change_and_the_attempt_is_recorded():
    data = make_review_run()
    operator = make_user("rev-operator", role="operator")

    response = auth_client(operator).post(
        _url(data, data.accepted),
        {"value": "9.90", "reason": "تلاش غیرمجاز"},
        format="json",
    )

    assert response.status_code == 403
    assert data.accepted.versions.count() == 1
    event = SecurityEvent.objects.filter(actor=operator).first()
    assert event is not None
    assert event.action == SecurityEvent.Action.PERMISSION_DENIED
    assert f"/api/reporting/results/{data.accepted.pk}/review/" in event.resource


def test_a_stale_expected_version_is_refused():
    data = make_review_run()
    client = auth_client(make_user("rev-tm4", role="technical_manager"))
    response = client.post(
        _url(data, data.accepted),
        {"value": "9.90", "reason": "بازبینی", "expected_version_no": 7},
        format="json",
    )

    assert response.status_code == 409
    assert response.json()["code"] == "stale_result"
    assert response.json()["current_version_no"] == 1
    assert data.accepted.versions.count() == 1
