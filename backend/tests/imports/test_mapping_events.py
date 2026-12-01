"""FR-006 — every mapping change appends an immutable event with actor, time and reason."""
from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.imports.models import MappingEvent, SampleIdMapping

from ..fixtures.raw_identifiers import make_sample, stored_file

pytestmark = pytest.mark.django_db


def _client(username: str) -> APIClient:
    user = get_user_model().objects.create_user(username, password="test-only-password")
    client = APIClient()
    client.force_authenticate(user)
    return client


def test_two_decisions_are_two_independent_events():
    uploaded = stored_file(raw_ids=("s1",))
    make_sample("BMU-S1")
    make_sample("BMU-S2")
    first_client = _client("first")
    second_client = _client("second")

    first = first_client.post(
        f"/api/imports/files/{uploaded.id}/mappings",
        {"raw_text": "s1", "sample_code": "BMU-S1", "reason": "ثبت اولیه"},
        format="json",
    ).json()["mapping"]

    second = second_client.post(
        f"/api/imports/files/{uploaded.id}/mappings",
        {"raw_text": "s1", "sample_code": "BMU-S2", "reason": "اصلاح پس از بازبینی"},
        format="json",
    ).json()["mapping"]

    events = list(MappingEvent.objects.filter(mapping_id=first["id"]).order_by("id"))

    assert len(events) == 2
    assert events[0].new_value == "draft:BMU-S1"
    assert events[1].new_value == "draft:BMU-S2"
    assert events[0].reason == "ثبت اولیه"
    assert events[1].reason == "اصلاح پس از بازبینی"
    assert events[0].actor != events[1].actor
    assert events[0].created_at <= events[1].created_at
    assert first["id"] == second["id"]


def test_approval_is_its_own_event():
    uploaded = stored_file(raw_ids=("s1",))
    make_sample("BMU-S1")
    client = _client("approver")

    mapping_id = client.post(
        f"/api/imports/files/{uploaded.id}/mappings",
        {"raw_text": "s1", "sample_code": "BMU-S1"},
        format="json",
    ).json()["mapping"]["id"]

    client.post(
        f"/api/imports/files/{uploaded.id}/mappings/{mapping_id}/approve",
        {"reason": "تأیید نهایی"},
        format="json",
    )

    events = list(MappingEvent.objects.filter(mapping_id=mapping_id).order_by("id"))
    assert [event.new_value for event in events] == ["draft:BMU-S1", "approved:BMU-S1"]


def test_event_rows_cannot_be_edited_or_deleted():
    uploaded = stored_file(raw_ids=("s1",))
    sample = make_sample("BMU-S1")
    mapping = SampleIdMapping.objects.create(
        source_file=uploaded, raw_text="s1", sample=sample
    )
    event = MappingEvent.objects.create(
        source_file=uploaded,
        mapping=mapping,
        target=MappingEvent.TARGET_MAPPING,
        previous_value="",
        new_value="draft:BMU-S1",
    )

    event.new_value = "approved:BMU-S9"
    with pytest.raises(ValueError):
        event.save()

    with pytest.raises(ValueError):
        event.delete()

    assert MappingEvent.objects.get(pk=event.pk).new_value == "draft:BMU-S1"


def test_approved_mapping_cannot_be_reapproved_into_a_second_event():
    uploaded = stored_file(raw_ids=("s1",))
    make_sample("BMU-S1")
    client = _client("repeat")

    mapping_id = client.post(
        f"/api/imports/files/{uploaded.id}/mappings",
        {"raw_text": "s1", "sample_code": "BMU-S1"},
        format="json",
    ).json()["mapping"]["id"]

    for _ in range(2):
        approved = client.post(
            f"/api/imports/files/{uploaded.id}/mappings/{mapping_id}/approve",
            {"reason": "تأیید"},
            format="json",
        )
        assert approved.status_code == 200

    assert MappingEvent.objects.filter(mapping_id=mapping_id).count() == 2
