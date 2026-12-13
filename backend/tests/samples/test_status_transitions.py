"""A18 — the sample status path records every step and refuses illegal ones (017 US2)."""
from __future__ import annotations

import pytest

from apps.samples.models import Sample, SampleError, SampleStatusEvent
from apps.samples.services import transition_status
from tests.accounts.helpers import auth_client, make_user
from tests.samples.helpers import make_sample

pytestmark = pytest.mark.django_db


def test_the_allowed_step_is_recorded_with_actor_and_time():
    sample = make_sample()
    operator = make_user("status-op", role="operator")

    response = auth_client(operator).post(
        f"/api/samples/samples/{sample.pk}/status/",
        {"status": "queued", "reason": "تحویل به آزمایشگاه"},
        format="json",
    )

    assert response.status_code == 200, response.content
    sample.refresh_from_db()
    assert sample.status == "queued"
    event = sample.status_events.get()
    assert (event.from_status, event.to_status) == ("accepted", "queued")
    assert event.actor_id == operator.pk
    assert event.reason == "تحویل به آزمایشگاه"
    assert event.created_at is not None


def test_a_skipped_step_is_refused_with_409():
    sample = make_sample()
    operator = make_user("status-op2", role="operator")

    response = auth_client(operator).post(
        f"/api/samples/samples/{sample.pk}/status/",
        {"status": "reported", "reason": "میان‌بر"},
        format="json",
    )

    assert response.status_code == 409
    assert response.json()["code"] == "transition_not_allowed"
    assert SampleStatusEvent.objects.count() == 0


def test_a_backward_step_needs_the_special_permission():
    sample = make_sample()
    for step in ("queued", "resulted", "reviewed", "reported"):
        transition_status(actor=None, sample=sample, to_status=step)
    operator = make_user("status-op3", role="operator")

    refused = auth_client(operator).post(
        f"/api/samples/samples/{sample.pk}/status/",
        {"status": "queued", "reason": "اشتباه پذیرش", "allow_backward": True},
        format="json",
    )
    assert refused.status_code == 409
    assert refused.json()["code"] == "transition_not_allowed"
    sample.refresh_from_db()
    assert sample.status == "reported"


def test_the_scientific_role_may_step_back_from_reported_with_a_reason():
    sample = make_sample()
    for step in ("queued", "resulted", "reviewed", "reported"):
        transition_status(actor=None, sample=sample, to_status=step)
    manager = make_user("status-tm", role="technical_manager")

    response = auth_client(manager).post(
        f"/api/samples/samples/{sample.pk}/status/",
        {"status": "reviewed", "reason": "اصلاح بازبینی", "allow_backward": True},
        format="json",
    )

    assert response.status_code == 200, response.content
    sample.refresh_from_db()
    assert sample.status == "reviewed"
    assert SampleStatusEvent.objects.filter(
        from_status="reported", to_status="reviewed", actor=manager
    ).exists()


def test_a_backward_step_without_a_reason_is_refused():
    sample = make_sample()
    sample.status = Sample.Status.REPORTED
    sample.save(update_fields=["status"])

    with pytest.raises(SampleError) as caught:
        transition_status(
            actor=None, sample=sample, to_status="reviewed", allow_backward=True
        )

    assert caught.value.code == "reason_required"


def test_a_voided_sample_does_not_move_again():
    sample = make_sample()
    sample.status = Sample.Status.VOIDED
    sample.save(update_fields=["status"])

    with pytest.raises(SampleError) as caught:
        transition_status(actor=None, sample=sample, to_status="queued")

    assert caught.value.code == "transition_not_allowed"
