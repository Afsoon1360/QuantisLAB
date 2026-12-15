"""024 — the complete reception form fields of spec §4.1."""
from __future__ import annotations

from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.audit.services.retention import redact_record
from apps.samples.models import SampleError
from apps.samples.services import ReceptionPayload, accept_sample
from tests.accounts.helpers import make_user
from tests.samples.helpers import make_project

pytestmark = pytest.mark.django_db


def _client(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _payload(project, **overrides) -> ReceptionPayload:
    values = {
        "project": project,
        "origin": "external",
        "bringer_name": "SYN-BRINGER",
        "bringer_phone": "09120000000",
        "bringer_address": "SYN-ADDR",
        "bringer_landline": "02100000000",
        "bringer_national_id": "0000000000",
        "sample_type": "خاک ساختگی",
        "quantity": Decimal("250.5"),
        "quantity_unit": "g",
        "container_count": 2,
        "description": "SYN-DESC",
        "sample_location": "SYN-SITE",
        "priority": "urgent",
        "receiver_name": "SYN-RECEIVER",
    }
    values.update(overrides)
    return ReceptionPayload(**values)


def test_all_reception_fields_are_stored():
    sample = accept_sample(_payload(make_project()))

    sample.refresh_from_db()
    assert sample.bringer_address == "SYN-ADDR"
    assert sample.bringer_landline == "02100000000"
    assert sample.bringer_national_id == "0000000000"
    assert sample.sample_type == "خاک ساختگی"
    assert sample.quantity == Decimal("250.5")
    assert sample.quantity_unit == "g"
    assert sample.container_count == 2
    assert sample.description == "SYN-DESC"
    assert sample.sample_location == "SYN-SITE"
    assert sample.priority == "urgent"
    assert sample.receiver_name == "SYN-RECEIVER"


def test_bringer_name_is_required_for_internal_and_external():
    project = make_project()
    for origin in ("internal", "external"):
        with pytest.raises(SampleError) as caught:
            accept_sample(
                ReceptionPayload(
                    project=project, origin=origin, bringer_name=" ", bringer_phone="0912"
                )
            )
        assert caught.value.code == "bringer_required"


def test_one_contact_way_is_required():
    project = make_project()
    with pytest.raises(SampleError) as caught:
        accept_sample(
            ReceptionPayload(project=project, origin="internal", bringer_name="SYN")
        )
    assert caught.value.code == "bringer_contact_required"

    sample = accept_sample(
        ReceptionPayload(
            project=project,
            origin="internal",
            bringer_name="SYN",
            bringer_landline="02100000000",
        )
    )
    assert sample.bringer_landline == "02100000000"


def test_quantity_and_container_count_must_be_positive():
    project = make_project()
    with pytest.raises(SampleError) as zero:
        accept_sample(_payload(project, quantity=Decimal("0")))
    assert zero.value.code == "invalid_quantity"
    with pytest.raises(SampleError) as no_unit:
        accept_sample(_payload(project, quantity_unit=" "))
    assert no_unit.value.code == "quantity_unit_required"
    with pytest.raises(SampleError) as containers:
        accept_sample(_payload(project, container_count=0))
    assert containers.value.code == "invalid_container_count"


def test_optional_fields_stay_empty_and_no_default_is_invented():
    sample = accept_sample(
        ReceptionPayload(
            project=make_project(),
            origin="internal",
            bringer_name="SYN",
            bringer_phone="0912",
        )
    )
    assert sample.sample_type == ""
    assert sample.quantity is None
    assert sample.quantity_unit == ""
    assert sample.container_count is None
    assert sample.priority == "normal"


def test_api_hides_identity_fields_from_operator_and_shows_them_to_manager():
    sample = accept_sample(_payload(make_project()))
    operator = make_user("rf-op", role="operator")
    manager = make_user("rf-tm", role="technical_manager")

    operator_row = _client(operator).get(
        f"/api/samples/samples/{sample.pk}/"
    ).json()["sample"]
    manager_row = _client(manager).get(
        f"/api/samples/samples/{sample.pk}/"
    ).json()["sample"]

    assert operator_row["sample_type"] == "خاک ساختگی"
    assert operator_row["quantity"] == "250.5000000000"
    assert operator_row["priority"] == "urgent"
    assert "bringer" not in operator_row
    assert manager_row["bringer"]["address"] == "SYN-ADDR"
    assert manager_row["bringer"]["landline"] == "02100000000"
    assert manager_row["bringer"]["national_id"] == "0000000000"


def test_redaction_clears_the_new_identity_fields():
    sample = accept_sample(_payload(make_project()))
    requester = make_user("rf-requester", role="technical_manager")
    approver = make_user("rf-approver", role="admin")

    redact_record(
        sample=sample,
        reason="درخواست آزمایشی",
        requested_by=requester,
        approved_by=approver,
        confirm=True,
    )
    sample.refresh_from_db()
    assert sample.bringer_address == ""
    assert sample.bringer_landline == ""
    assert sample.bringer_national_id == ""
    assert sample.receiver_name == ""
    assert sample.sample_type == "خاک ساختگی"
    assert sample.reception_number
