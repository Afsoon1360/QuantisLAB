"""013 US4 — bulk approval never takes a row that still has an open warning."""
from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from apps.reporting.models import ResultVersion
from tests.accounts.helpers import auth_client, make_user
from tests.fixtures.review_data import make_review_run

pytestmark = pytest.mark.django_db

URL = "/api/reporting/results/bulk-approve/"


def test_bulk_approval_requires_explicit_confirmation():
    data = make_review_run()
    response = auth_client(make_user("rev-bulk0", role="technical_manager")).post(
        URL, {"ids": [data.accepted.pk]}, format="json"
    )

    assert response.status_code == 400
    assert response.json()["code"] == "confirmation_required"
    assert data.accepted.versions.get(version_no=1).status == ResultVersion.Status.DRAFT


def test_warned_row_is_skipped_and_clean_row_is_approved():
    data = make_review_run()
    response = auth_client(make_user("rev-bulk1", role="technical_manager")).post(
        URL,
        {"ids": [data.accepted.pk, data.warned.pk], "confirm": True},
        format="json",
    )

    assert response.status_code == 200
    payload = response.json()
    assert [row["id"] for row in payload["approved"]] == [data.accepted.pk]
    assert [(row["id"], row["code"]) for row in payload["skipped"]] == [
        (data.warned.pk, "open_warning")
    ]
    assert data.accepted.versions.get(version_no=1).status == ResultVersion.Status.APPROVED
    assert data.warned.versions.get(version_no=1).status == ResultVersion.Status.DRAFT


def test_bulk_approval_refuses_a_stale_version():
    data = make_review_run()
    response = auth_client(make_user("rev-bulk2", role="technical_manager")).post(
        URL,
        {
            "ids": [data.accepted.pk],
            "confirm": True,
            "expected": {str(data.accepted.pk): 4},
        },
        format="json",
    )

    payload = response.json()
    assert payload["approved"] == []
    assert payload["skipped"][0]["code"] == "stale_result"


def test_operator_cannot_use_bulk_approval():
    data = make_review_run()
    response = auth_client(make_user("rev-bulk3", role="operator")).post(
        URL, {"ids": [data.accepted.pk], "confirm": True}, format="json"
    )

    assert response.status_code == 403
    assert data.accepted.versions.get(version_no=1).status == ResultVersion.Status.DRAFT


def test_anonymous_bulk_approval_is_refused():
    assert APIClient().post(URL, {"ids": [1]}, format="json").status_code == 401
