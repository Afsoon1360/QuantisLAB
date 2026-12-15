"""027 — reference material registry fields from spec §5."""
from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from apps.rules.models import ReferenceMaterial
from tests.accounts.helpers import make_user

pytestmark = pytest.mark.django_db

URL = "/api/rules/reference-materials"


def _client(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def test_manager_creates_a_material_with_registry_fields():
    manager = make_user("rm-tm", role="technical_manager")
    response = _client(manager).post(
        URL,
        {
            "code": "SYN-RM-1",
            "name": "مادهٔ آزمایشی",
            "kind": "crm",
            "batch": "SYN-BATCH",
            "certificate_ref": "SYN-CERT-9",
            "matrix": "آب ساختگی",
            "is_certified": True,
        },
        format="json",
    )

    assert response.status_code == 201
    material = ReferenceMaterial.objects.get(code="SYN-RM-1")
    assert material.kind == "crm"
    assert material.batch == "SYN-BATCH"
    assert material.certificate_ref == "SYN-CERT-9"
    assert material.matrix == "آب ساختگی"


def test_list_returns_the_registry_fields():
    ReferenceMaterial.objects.create(
        code="SYN-RM-2",
        kind="lcs",
        batch="SYN-B2",
        certificate_ref="SYN-C2",
        matrix="خاک ساختگی",
    )
    manager = make_user("rm-tm2", role="technical_manager")

    rows = _client(manager).get(URL).json()["materials"]

    row = next(item for item in rows if item["code"] == "SYN-RM-2")
    assert row["kind"] == "lcs"
    assert row["batch"] == "SYN-B2"
    assert row["certificate_ref"] == "SYN-C2"
    assert row["matrix"] == "خاک ساختگی"


def test_blank_fields_stay_empty_and_are_not_guessed():
    manager = make_user("rm-tm3", role="technical_manager")
    response = _client(manager).post(URL, {"code": "SYN-RM-3"}, format="json")

    assert response.status_code == 201
    material = ReferenceMaterial.objects.get(code="SYN-RM-3")
    assert material.kind == ""
    assert material.batch == ""
    assert material.certificate_ref == ""
    assert material.matrix == ""


def test_unknown_kind_and_unknown_field_are_refused():
    manager = make_user("rm-tm4", role="technical_manager")
    bad_kind = _client(manager).post(
        URL, {"code": "SYN-RM-4", "kind": "not-a-kind"}, format="json"
    )
    assert bad_kind.status_code == 400

    unknown = _client(manager).post(
        URL, {"code": "SYN-RM-5", "free_formula": "x"}, format="json"
    )
    assert unknown.status_code == 400


def test_operator_cannot_create_a_reference_material():
    operator = make_user("rm-op", role="operator")
    response = _client(operator).post(URL, {"code": "SYN-RM-6"}, format="json")

    assert response.status_code == 403
