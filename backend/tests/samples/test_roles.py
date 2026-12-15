"""A21 — only the scientific role changes a sample; refusals are recorded."""
from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import SecurityEvent
from apps.samples.services import ReceptionPayload, accept_sample
from tests.accounts.helpers import make_user
from tests.samples.helpers import make_project

pytestmark = pytest.mark.django_db


def _client(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def test_operator_cannot_change_origin_and_the_attempt_is_recorded():
    project = make_project()
    sample = accept_sample(ReceptionPayload(project=project, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000"))
    operator = make_user("role-op", role="operator")

    response = _client(operator).post(
        f"/api/samples/samples/{sample.pk}/origin/",
        {"origin": "external", "reason": "ادعای مشتری"},
        format="json",
    )

    assert response.status_code == 403
    sample.refresh_from_db()
    assert sample.origin == "internal"
    assert SecurityEvent.objects.filter(
        actor=operator, action=SecurityEvent.Action.PERMISSION_DENIED
    ).exists()


def test_technical_manager_changes_origin_with_a_reason_and_an_audit_event():
    project = make_project()
    sample = accept_sample(ReceptionPayload(project=project, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000"))
    manager = make_user("role-tm", role="technical_manager")

    response = _client(manager).post(
        f"/api/samples/samples/{sample.pk}/origin/",
        {"origin": "external", "reason": "اصلاح منشأ پس از تماس مشتری"},
        format="json",
    )

    assert response.status_code == 200
    sample.refresh_from_db()
    assert sample.origin == "external"
    event = sample.events.first()
    assert event.action == "origin_changed"
    assert event.detail == {"from": "internal", "to": "external"}
    assert event.actor_id == manager.pk


def test_a_change_without_a_reason_is_refused():
    project = make_project()
    sample = accept_sample(ReceptionPayload(project=project, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000"))
    manager = make_user("role-tm2", role="technical_manager")

    response = _client(manager).post(
        f"/api/samples/samples/{sample.pk}/origin/",
        {"origin": "external", "reason": " "},
        format="json",
    )

    assert response.status_code == 409
    assert response.json()["code"] == "reason_required"


def test_the_reception_number_cannot_be_rewritten():
    project = make_project()
    sample = accept_sample(ReceptionPayload(project=project, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000"))

    sample.reception_number = "1405-08-9999"
    with pytest.raises(ValueError):
        sample.save()
