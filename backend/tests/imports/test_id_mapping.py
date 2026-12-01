"""A11 — a raw id is connected to a sample only by an explicit, recorded approval.

The synthetic fixture uses ``s1`` in the raw file and ``BMU-S1`` as the laboratory
sample. No fuzzy or automatic match exists: before approval the identifier stays
"نامشخص" and the file stays in NEEDS_MAPPING.
"""
from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.imports.models import MappingEvent, SampleIdMapping, UploadedFile

from ..fixtures.raw_identifiers import make_sample, stored_file

pytestmark = pytest.mark.django_db


def _client() -> APIClient:
    user = get_user_model().objects.create_user("expert", password="test-only-password")
    client = APIClient()
    client.force_authenticate(user)
    return client


def _identifiers(client: APIClient, file_id: int) -> dict:
    response = client.get(f"/api/imports/files/{file_id}/identifiers")
    assert response.status_code == 200, response.content
    return response.json()


def test_identifiers_are_listed_with_counts_and_no_guessed_sample():
    uploaded = stored_file(raw_ids=("s1",))
    make_sample("BMU-S1")

    payload = _identifiers(_client(), uploaded.id)

    assert payload["identifier_count"] == 1
    assert payload["unmapped_count"] == 1
    assert payload["ready_for_qc"] is False
    entry = payload["identifiers"][0]
    assert entry["raw_text"] == "s1"
    assert entry["reading_count"] == 2
    assert entry["mapping"] is None
    assert entry["conflict_sample_codes"] == []


def test_before_approval_nothing_is_connected():
    uploaded = stored_file(raw_ids=("s1",))
    make_sample("BMU-S1")
    client = _client()

    created = client.post(
        f"/api/imports/files/{uploaded.id}/mappings",
        {"raw_text": "s1", "sample_code": "BMU-S1", "reason": "ثبت دستی کارشناس"},
        format="json",
    )

    assert created.status_code == 201, created.content
    assert created.json()["mapping"]["status"] == SampleIdMapping.Status.DRAFT
    assert created.json()["ready_for_qc"] is False
    assert SampleIdMapping.objects.filter(status=SampleIdMapping.Status.APPROVED).count() == 0

    uploaded.refresh_from_db()
    assert uploaded.parse_status == UploadedFile.ParseStatus.NEEDS_MAPPING


def test_approval_connects_the_sample_and_records_the_decision():
    uploaded = stored_file(raw_ids=("s1",))
    make_sample("BMU-S1")
    client = _client()

    mapping_id = client.post(
        f"/api/imports/files/{uploaded.id}/mappings",
        {"raw_text": "s1", "sample_code": "BMU-S1", "reason": "ثبت دستی کارشناس"},
        format="json",
    ).json()["mapping"]["id"]

    approved = client.post(
        f"/api/imports/files/{uploaded.id}/mappings/{mapping_id}/approve",
        {"reason": "بازبینی سرپرست"},
        format="json",
    )

    assert approved.status_code == 200, approved.content
    body = approved.json()
    assert body["mapping"]["status"] == SampleIdMapping.Status.APPROVED
    assert body["mapping"]["sample_code"] == "BMU-S1"
    assert body["ready_for_qc"] is True

    uploaded.refresh_from_db()
    assert uploaded.parse_status == UploadedFile.ParseStatus.READY_FOR_QC

    identifiers = _identifiers(client, uploaded.id)
    assert identifiers["identifiers"][0]["mapping"]["sample_code"] == "BMU-S1"
    assert identifiers["unmapped_count"] == 0

    events = MappingEvent.objects.filter(mapping_id=mapping_id).order_by("id")
    assert [event.new_value for event in events] == [
        "draft:BMU-S1",
        "approved:BMU-S1",
    ]
    assert all(event.actor is not None for event in events)


def test_an_unknown_sample_code_is_refused_instead_of_created():
    uploaded = stored_file(raw_ids=("s1",))
    make_sample("BMU-S1")

    response = _client().post(
        f"/api/imports/files/{uploaded.id}/mappings",
        {"raw_text": "s1", "sample_code": "BMU-S9"},
        format="json",
    )

    assert response.status_code == 400
    assert response.json()["code"] == "sample_not_found"
    assert SampleIdMapping.objects.count() == 0


def test_raw_text_is_compared_exactly_and_never_fuzzily():
    uploaded = stored_file(raw_ids=("s1",))
    make_sample("BMU-S1")
    client = _client()

    created = client.post(
        f"/api/imports/files/{uploaded.id}/mappings",
        {"raw_text": "S1", "sample_code": "BMU-S1"},
        format="json",
    )
    assert created.status_code == 201

    payload = _identifiers(client, uploaded.id)
    by_raw = {entry["raw_text"]: entry for entry in payload["identifiers"]}

    # The differently-cased text is stored as its own key and is never applied to the
    # existing ``s1`` reading: exact text only, no normalisation and no fuzzy match.
    assert set(by_raw) == {"s1"}
    assert by_raw["s1"]["mapping"] is None
    assert SampleIdMapping.objects.get().raw_text == "S1"
    assert SampleIdMapping.objects.get().status == SampleIdMapping.Status.DRAFT


def test_anonymous_mapping_request_is_rejected():
    uploaded = stored_file(raw_ids=("s1",))
    make_sample("BMU-S1")

    response = APIClient().post(
        f"/api/imports/files/{uploaded.id}/mappings",
        {"raw_text": "s1", "sample_code": "BMU-S1"},
        format="json",
    )

    assert response.status_code in {401, 403}
    assert SampleIdMapping.objects.count() == 0
