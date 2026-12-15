"""A17 — internal and external samples are recorded and reported separately."""
from __future__ import annotations

from zoneinfo import ZoneInfo

import pytest
from django.conf import settings
from rest_framework.test import APIClient

from apps.samples.models import SampleError
from apps.samples.services import ReceptionPayload, accept_sample
from tests.accounts.helpers import make_user
from tests.samples.helpers import make_project

pytestmark = pytest.mark.django_db

TEHRAN = ZoneInfo(settings.TIME_ZONE)


def _client(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def test_external_sample_needs_a_bringer_name():
    project = make_project()

    with pytest.raises(SampleError) as caught:
        accept_sample(ReceptionPayload(project=project, origin="external"))

    assert caught.value.code == "bringer_required"


def test_list_separates_internal_and_external_with_bringer_details_for_authorised_user():
    project = make_project()
    accept_sample(ReceptionPayload(project=project, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000"))
    external = accept_sample(
        ReceptionPayload(
            project=project,
            origin="external",
            bringer_name="آورندهٔ آزمایشی",
            bringer_org="شرکت آزمایشی",
            bringer_phone="09120000000",
        )
    )
    manager = make_user("origin-tm", role="technical_manager")

    response = _client(manager).get("/api/samples/samples/")

    assert response.status_code == 200
    body = response.json()
    assert len(body["internal"]) == 1
    assert len(body["external"]) == 1
    assert body["external"][0]["reception_number"] == external.reception_number
    assert body["external"][0]["bringer"]["name"] == "آورندهٔ آزمایشی"


def test_operator_sees_the_sample_but_not_the_bringer_details():
    project = make_project()
    accept_sample(
        ReceptionPayload(project=project, origin="external", bringer_name="آورندهٔ آزمایشی", bringer_phone="09120000000")
    )
    operator = make_user("origin-op", role="operator")

    response = _client(operator).get("/api/samples/samples/?origin=external")

    assert response.status_code == 200
    row = response.json()["external"][0]
    assert row["origin"] == "external"
    assert "bringer" not in row


def test_origin_filter_returns_only_the_requested_group():
    project = make_project()
    accept_sample(ReceptionPayload(project=project, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000"))
    accept_sample(
        ReceptionPayload(project=project, origin="external", bringer_name="آورنده", bringer_phone="09120000000")
    )
    manager = make_user("origin-tm2", role="technical_manager")

    body = _client(manager).get("/api/samples/samples/?origin=internal").json()

    assert body["count"] == 1
    assert body["internal"][0]["origin"] == "internal"
    assert body["external"] == []
