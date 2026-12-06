"""Dashboard summary counts come from stored rows (014 FR-001, T006)."""
from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from tests.accounts.helpers import make_user
from tests.dashboard.fixtures import (
    accepted_qc,
    failed_file,
    file_with_approved_mapping,
    file_with_unmapped_id,
    rejected_qc,
)

pytestmark = pytest.mark.django_db


def _client(user=None) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user or make_user("dashboard-operator"))
    return client


def test_summary_counts_files_errors_mappings_and_qc():
    failed_file("dashfailed")
    file_with_unmapped_id("dashunmapped")
    mapped = file_with_approved_mapping("dashmapped")
    accepted_qc(mapped, element="Cu", observed="9.60", reference="10.00")
    rejected_qc(mapped, element="Zn")

    response = _client().get("/api/dashboard/summary/")

    assert response.status_code == 200
    counts = response.json()["counts"]
    assert counts["files"] == 3
    assert counts["parse_errors"] == 1
    assert counts["unmapped_files"] == 1
    assert counts["qc_accepted"] == 1
    assert counts["qc_rejected"] == 1
    # No file has an approved method attached in this fixture.
    assert counts["files_without_method"] == 3


def test_summary_cards_are_labelled_and_linked():
    failed_file("dashcards")

    cards = {card["key"]: card for card in _client().get("/api/dashboard/summary/").json()["cards"]}

    assert set(cards) == {
        "files",
        "parse_errors",
        "unmapped_codes",
        "qc_accepted",
        "qc_rejected",
        "pending_review",
    }
    assert cards["parse_errors"]["value"] == 1
    assert cards["parse_errors"]["href"] == "/imports?filter=parse_failed"
    for card in cards.values():
        assert card["label"]
        assert card["href"]


def test_summary_numbers_match_the_destination_lists():
    failed_file("dashmatch1")
    file_with_unmapped_id("dashmatch2")
    mapped = file_with_approved_mapping("dashmatch3")
    accepted_qc(mapped, element="Cu")
    rejected_qc(mapped, element="Ni")

    client = _client()
    summary = client.get("/api/dashboard/summary/").json()

    by_filter = {}
    for name in ("parse_failed", "unmapped", "no_method"):
        by_filter[name] = client.get(f"/api/imports/files?filter={name}").json()

    assert by_filter["parse_failed"]["count"] == summary["counts"]["parse_errors"]
    assert by_filter["parse_failed"]["filter"] == "parse_failed"
    assert by_filter["unmapped"]["count"] == summary["counts"]["unmapped_files"]
    assert by_filter["no_method"]["count"] == summary["counts"]["files_without_method"]

    accepted = client.get("/api/dashboard/qc-evaluations/?status=accepted").json()
    rejected = client.get("/api/dashboard/qc-evaluations/?status=rejected").json()
    assert accepted["count"] == summary["counts"]["qc_accepted"]
    assert rejected["count"] == summary["counts"]["qc_rejected"]

    pending = client.get("/api/dashboard/pending/").json()
    assert pending["counts"] == summary["pending"]


def test_unknown_file_filter_is_ignored():
    failed_file("dashfilter")

    payload = _client().get("/api/imports/files?filter=anything").json()

    assert payload["filter"] is None
    assert payload["count"] == 1


def test_dashboard_requires_a_session():
    assert APIClient().get("/api/dashboard/summary/").status_code == 401


def test_user_without_import_view_is_refused():
    nobody = make_user("dashboard-nobody", role=None)

    assert _client(nobody).get("/api/dashboard/pending/").status_code == 403
