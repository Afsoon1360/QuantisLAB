"""FR-004 — the same raw id mapped to two different samples in two files is a conflict."""
from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.imports.models import UploadedFile
from apps.imports.services.id_mapping import conflicts_for_file, is_ready_for_qc

from ..fixtures.raw_identifiers import make_sample, stored_file

pytestmark = pytest.mark.django_db


def _client() -> APIClient:
    user = get_user_model().objects.create_user("supervisor", password="test-only-password")
    client = APIClient()
    client.force_authenticate(user)
    return client


def _approve(client: APIClient, file_id: int, raw_text: str, sample_code: str) -> None:
    mapping_id = client.post(
        f"/api/imports/files/{file_id}/mappings",
        {"raw_text": raw_text, "sample_code": sample_code, "reason": "نگاشت دستی"},
        format="json",
    ).json()["mapping"]["id"]
    response = client.post(
        f"/api/imports/files/{file_id}/mappings/{mapping_id}/approve",
        {"reason": "تأیید"},
        format="json",
    )
    assert response.status_code == 200, response.content


def test_same_raw_id_with_two_samples_is_a_conflict():
    first = stored_file(raw_ids=("s1",), filename="first.xlsx")
    second = stored_file(raw_ids=("s1",), filename="second.xlsx")
    make_sample("BMU-S1")
    make_sample("BMU-S2")
    client = _client()

    _approve(client, first.id, "s1", "BMU-S1")
    _approve(client, second.id, "s1", "BMU-S2")

    assert conflicts_for_file(second) == {"s1": ["BMU-S1"]}
    assert conflicts_for_file(first) == {"s1": ["BMU-S2"]}

    second.refresh_from_db()
    assert second.parse_status == UploadedFile.ParseStatus.NEEDS_MAPPING
    assert is_ready_for_qc(second) is False


def test_conflict_is_reported_by_the_identifiers_endpoint():
    first = stored_file(raw_ids=("s1",), filename="first.xlsx")
    second = stored_file(raw_ids=("s1",), filename="second.xlsx")
    make_sample("BMU-S1")
    make_sample("BMU-S2")
    client = _client()

    _approve(client, first.id, "s1", "BMU-S1")
    _approve(client, second.id, "s1", "BMU-S2")

    payload = client.get(f"/api/imports/files/{second.id}/identifiers").json()

    assert payload["ready_for_qc"] is False
    assert payload["unmapped_count"] == 1
    assert payload["identifiers"][0]["conflict_sample_codes"] == ["BMU-S1"]


def test_same_sample_in_two_files_is_not_a_conflict():
    first = stored_file(raw_ids=("s1",), filename="first.xlsx")
    second = stored_file(raw_ids=("s1",), filename="second.xlsx")
    make_sample("BMU-S1")
    client = _client()

    _approve(client, first.id, "s1", "BMU-S1")
    _approve(client, second.id, "s1", "BMU-S1")

    assert conflicts_for_file(first) == {}
    assert conflicts_for_file(second) == {}
    second.refresh_from_db()
    assert second.parse_status == UploadedFile.ParseStatus.READY_FOR_QC
