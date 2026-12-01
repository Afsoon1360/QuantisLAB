"""FR-003 / SC-004 — a file does not reach QC evaluation while a mapping is open."""
from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.imports.models import AuditEvent, SampleIdMapping, UploadedFile
from apps.imports.services.id_mapping import is_ready_for_qc, unmapped_identifiers

from ..fixtures.raw_identifiers import make_sample, stored_file

pytestmark = pytest.mark.django_db


def _client(user=None) -> APIClient:
    account = user or get_user_model().objects.create_user("gate", password="test-only-password")
    client = APIClient()
    client.force_authenticate(account)
    return client


def _map_and_approve(client: APIClient, file_id: int, raw_text: str, sample_code: str) -> int:
    mapping_id = client.post(
        f"/api/imports/files/{file_id}/mappings",
        {"raw_text": raw_text, "sample_code": sample_code, "reason": "نگاشت دستی"},
        format="json",
    ).json()["mapping"]["id"]
    approved = client.post(
        f"/api/imports/files/{file_id}/mappings/{mapping_id}/approve",
        {"reason": "تأیید سرپرست"},
        format="json",
    )
    assert approved.status_code == 200, approved.content
    return mapping_id


def test_one_open_identifier_keeps_the_file_in_needs_mapping():
    uploaded = stored_file(raw_ids=("s1", "ncs5"))
    make_sample("BMU-S1")
    make_sample("BMU-NCS5")
    client = _client()

    _map_and_approve(client, uploaded.id, "s1", "BMU-S1")

    uploaded.refresh_from_db()
    assert uploaded.parse_status == UploadedFile.ParseStatus.NEEDS_MAPPING
    assert is_ready_for_qc(uploaded) is False
    assert unmapped_identifiers(uploaded) == ["ncs5"]


def test_all_identifiers_approved_opens_the_gate():
    uploaded = stored_file(raw_ids=("s1", "ncs5"))
    make_sample("BMU-S1")
    make_sample("BMU-NCS5")
    client = _client()

    _map_and_approve(client, uploaded.id, "s1", "BMU-S1")
    _map_and_approve(client, uploaded.id, "ncs5", "BMU-NCS5")

    uploaded.refresh_from_db()
    assert uploaded.parse_status == UploadedFile.ParseStatus.READY_FOR_QC
    assert is_ready_for_qc(uploaded) is True
    assert unmapped_identifiers(uploaded) == []


def test_repointing_an_approved_mapping_closes_the_gate_again():
    uploaded = stored_file(raw_ids=("s1",))
    make_sample("BMU-S1")
    make_sample("BMU-S2")
    client = _client()

    _map_and_approve(client, uploaded.id, "s1", "BMU-S1")
    uploaded.refresh_from_db()
    assert uploaded.parse_status == UploadedFile.ParseStatus.READY_FOR_QC

    changed = client.post(
        f"/api/imports/files/{uploaded.id}/mappings",
        {"raw_text": "s1", "sample_code": "BMU-S2", "reason": "اصلاح نمونه"},
        format="json",
    )

    assert changed.status_code == 201, changed.content
    assert changed.json()["mapping"]["status"] == SampleIdMapping.Status.DRAFT
    assert changed.json()["ready_for_qc"] is False

    uploaded.refresh_from_db()
    assert uploaded.parse_status == UploadedFile.ParseStatus.NEEDS_MAPPING


def test_status_transitions_are_recorded_with_actor_and_reason():
    uploaded = stored_file(raw_ids=("s1",))
    make_sample("BMU-S1")
    client = _client()

    _map_and_approve(client, uploaded.id, "s1", "BMU-S1")

    transitions = [
        event.details
        for event in AuditEvent.objects.filter(
            action=AuditEvent.Action.STATUS_CHANGED, source_file=uploaded
        )
    ]
    targets = {(item["from_status"], item["to_status"]) for item in transitions}
    assert (
        UploadedFile.ParseStatus.NEEDS_MAPPING,
        UploadedFile.ParseStatus.READY_FOR_QC,
    ) in targets
    assert all(item["reason"] == "mapping_status_refreshed" for item in transitions)
