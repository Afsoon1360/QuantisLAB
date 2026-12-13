"""A17 — every sample has test requests with checked elements (017 US1)."""
from __future__ import annotations

import pytest

from apps.samples.models import SampleError
from apps.samples.models import TestRequest as TestRequestModel
from apps.samples.services import create_test_request
from tests.accounts.helpers import auth_client, make_user
from tests.samples.helpers import make_method_with_elements, make_sample, make_test_type

# The model is named TestRequest; pytest must not try to collect it as a test class.
TestRequestModel.__test__ = False

pytestmark = pytest.mark.django_db


def test_two_different_requests_are_both_kept_and_listed():
    sample = make_sample()
    operator = make_user("track-op", role="operator")
    test_type = make_test_type("ICP")
    method = make_method_with_elements("Cu", "Zn", "Fe")

    response = auth_client(operator).post(
        f"/api/samples/samples/{sample.pk}/requests/",
        {
            "test_type": test_type.pk,
            "method_version": method.pk,
            "requested_elements": ["Cu", "Zn"],
        },
        format="json",
    )
    assert response.status_code == 201, response.content

    second = create_test_request(
        actor=operator,
        sample=sample,
        test_type=test_type,
        method_version=method,
        requested_elements=["Fe"],
    )

    listed = auth_client(operator).get(f"/api/samples/samples/{sample.pk}/requests/")
    body = listed.json()

    assert listed.status_code == 200
    assert body["count"] == 2
    assert {row["id"] for row in body["requests"]} == {response.json()["id"], second.pk}
    assert TestRequestModel.objects.filter(sample=sample).count() == 2


def test_an_element_from_another_method_is_refused():
    sample = make_sample()
    operator = make_user("track-op2", role="operator")
    method = make_method_with_elements("Cu")

    response = auth_client(operator).post(
        f"/api/samples/samples/{sample.pk}/requests/",
        {"test_type": make_test_type("ICP-D").pk, "method_version": method.pk,
         "requested_elements": ["Pb"]},
        format="json",
    )

    assert response.status_code == 409
    assert response.json()["code"] == "element_not_in_method"
    assert TestRequestModel.objects.count() == 0


def test_an_unknown_element_without_a_method_is_refused():
    sample = make_sample()
    operator = make_user("track-op3", role="operator")
    make_method_with_elements("Cu")

    response = auth_client(operator).post(
        f"/api/samples/samples/{sample.pk}/requests/",
        {"test_type": make_test_type("ICP-X").pk, "requested_elements": ["Xx"]},
        format="json",
    )

    assert response.status_code == 409
    assert response.json()["code"] == "unknown_element"


def test_a_repeated_request_needs_an_explicit_confirmation():
    sample = make_sample()
    operator = make_user("track-op4", role="operator")
    test_type = make_test_type("ICP-Y")
    method = make_method_with_elements("Cu")

    body = {
        "test_type": test_type.pk,
        "method_version": method.pk,
        "requested_elements": ["Cu"],
    }
    first = auth_client(operator).post(
        f"/api/samples/samples/{sample.pk}/requests/", body, format="json"
    )
    assert first.status_code == 201

    refused = auth_client(operator).post(
        f"/api/samples/samples/{sample.pk}/requests/", body, format="json"
    )
    assert refused.status_code == 409
    assert refused.json()["code"] == "duplicate_request"

    confirmed = auth_client(operator).post(
        f"/api/samples/samples/{sample.pk}/requests/",
        {**body, "confirm_duplicate": True},
        format="json",
    )
    assert confirmed.status_code == 201
    assert confirmed.json()["duplicate_confirmed"] is True


def test_a_request_without_elements_is_stored_with_an_explicit_warning():
    sample = make_sample()
    operator = make_user("track-op5", role="operator")
    row = create_test_request(
        actor=operator,
        sample=sample,
        test_type=make_test_type("ICP-Z"),
        requested_elements=[],
    )

    assert row.element_warning is True
    assert row.requested_elements == []


def test_a_request_for_a_voided_sample_is_refused():
    sample = make_sample()
    operator = make_user("track-op6", role="operator")
    sample.status = "voided"
    sample.save(update_fields=["status"])

    with pytest.raises(SampleError) as caught:
        create_test_request(
            actor=operator,
            sample=sample,
            test_type=make_test_type("ICP-V"),
            requested_elements=["Cu"],
        )

    assert caught.value.code == "sample_voided"
