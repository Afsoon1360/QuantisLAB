"""FR-010 / T017 — only declared fields are accepted; approved edits get 409."""
from __future__ import annotations

import pytest

from apps.rules import services

from ..accounts.helpers import auth_client
from ..fixtures.hypothetical_rules import build_method, build_qc_rule

pytestmark = pytest.mark.django_db


def test_unknown_field_on_a_method_is_refused(tm_user):
    response = auth_client(tm_user).post(
        "/api/rules/methods",
        {"method_code": "ICP-F", "formula": "x*2"},
        format="json",
    )

    assert response.status_code == 400
    assert response.json()["code"] == "unknown_field"
    assert "formula" in response.json()["detail"]


def test_unknown_field_on_a_qc_rule_is_refused(tm_user):
    response = auth_client(tm_user).post(
        "/api/rules/qc",
        {
            "rule_set_code": "CRM-X",
            "qc_type": "crm_recovery",
            "comparison_basis": "percent_of_certified",
            "unit": "%",
            "upper_limit": "110",
            "threshold": "20",
        },
        format="json",
    )

    assert response.status_code == 400
    assert response.json()["code"] == "unknown_field"


def test_approved_method_edit_returns_409_with_the_new_draft_path(tm_user, tm2_user):
    method = build_method(actor=tm_user)
    services.approve_version(method, tm2_user)

    response = auth_client(tm2_user).patch(
        f"/api/rules/methods/{method.pk}", {"method_name": "تغییر"}, format="json"
    )

    assert response.status_code == 409
    assert response.json()["code"] == "version_locked"
    assert response.json()["hint"].endswith("/new-draft")


def test_draft_method_edit_is_accepted(tm_user):
    method = build_method(actor=tm_user)

    response = auth_client(tm_user).patch(
        f"/api/rules/methods/{method.pk}",
        {"method_name": "نام بازبینی‌شده"},
        format="json",
    )

    assert response.status_code == 200, response.content
    method.refresh_from_db()
    assert method.method_name == "نام بازبینی‌شده"


def test_rule_creation_requires_a_limit_and_a_unit(tm_user):
    no_limit = auth_client(tm_user).post(
        "/api/rules/qc",
        {
            "rule_set_code": "CRM-Y",
            "qc_type": "crm_recovery",
            "comparison_basis": "percent_of_certified",
            "unit": "%",
        },
        format="json",
    )
    no_unit = auth_client(tm_user).post(
        "/api/rules/qc",
        {
            "rule_set_code": "CRM-Z",
            "qc_type": "crm_recovery",
            "comparison_basis": "percent_of_certified",
            "unit": "",
            "upper_limit": "110",
        },
        format="json",
    )

    assert no_limit.status_code == 400
    assert no_limit.json()["code"] == "criterion_missing"
    assert no_unit.status_code == 400
    assert no_unit.json()["code"] == "unit_required"


def test_method_creation_through_the_api_starts_as_a_draft(tm_user):
    response = auth_client(tm_user).post(
        "/api/rules/methods",
        {"method_code": "ICP-API", "method_name": "روش آزمایشی"},
        format="json",
    )

    assert response.status_code == 201, response.content
    body = response.json()
    assert body["status"] == "draft"
    assert body["execution_mode"] == "off"
    assert build_qc_rule(rule_set_code="UNUSED") is not None
