"""FR-007 — a sample with history is never deleted; void keeps the trail."""
from __future__ import annotations

import pytest

from apps.samples.models import Sample, SampleError, SampleStatusEvent
from apps.samples.services import create_test_request
from tests.accounts.helpers import auth_client, make_user
from tests.samples.helpers import make_sample, make_test_type

pytestmark = pytest.mark.django_db


def test_a_delete_with_history_is_refused():
    sample = make_sample()
    test_type = make_test_type("ICP-DEL")
    create_test_request(
        actor=make_user("del-op", role="operator"),
        sample=sample,
        test_type=test_type,
        requested_elements=[],
    )

    with pytest.raises(SampleError) as caught:
        sample.delete()

    assert caught.value.code == "sample_not_deletable"
    assert Sample.objects.filter(pk=sample.pk).exists()


def test_void_keeps_the_sample_and_records_the_reason():
    sample = make_sample()
    manager = make_user("void-tm", role="technical_manager")

    response = auth_client(manager).post(
        f"/api/samples/samples/{sample.pk}/void/",
        {"reason": "شکستن ظرف پیش از آزمایش"},
        format="json",
    )

    assert response.status_code == 200, response.content
    sample.refresh_from_db()
    assert Sample.objects.filter(pk=sample.pk).exists()
    assert sample.status == Sample.Status.VOIDED
    assert sample.void_reason == "شکستن ظرف پیش از آزمایش"
    assert sample.voided_at is not None
    event = sample.status_events.get()
    assert (event.from_status, event.to_status) == ("accepted", "voided")
    assert event.actor_id == manager.pk


def test_void_without_a_reason_is_refused():
    sample = make_sample()
    manager = make_user("void-tm2", role="technical_manager")

    response = auth_client(manager).post(
        f"/api/samples/samples/{sample.pk}/void/",
        {"reason": " "},
        format="json",
    )

    assert response.status_code == 409
    assert response.json()["code"] == "reason_required"
    assert SampleStatusEvent.objects.count() == 0


def test_an_operator_cannot_void_a_sample():
    sample = make_sample()
    operator = make_user("void-op", role="operator")

    response = auth_client(operator).post(
        f"/api/samples/samples/{sample.pk}/void/",
        {"reason": "تلاش اپراتور"},
        format="json",
    )

    assert response.status_code == 403
    sample.refresh_from_db()
    assert sample.status == Sample.Status.ACCEPTED


def test_a_reported_sample_is_corrected_not_voided():
    sample = make_sample()
    sample.status = Sample.Status.REPORTED
    sample.save(update_fields=["status"])
    manager = make_user("void-tm3", role="technical_manager")

    response = auth_client(manager).post(
        f"/api/samples/samples/{sample.pk}/void/",
        {"reason": "گزارش صادر شده"},
        format="json",
    )

    assert response.status_code == 409
    assert response.json()["code"] == "reported_not_voidable"
