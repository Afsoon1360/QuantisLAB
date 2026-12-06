"""012 T010 — the settings page is read-only for a role that cannot approve."""
from __future__ import annotations

import pytest

from apps.accounts.models import SecurityEvent
from apps.rules.models import QcRuleVersion

from ..accounts.helpers import auth_client
from ..fixtures.hypothetical_rules import build_method, build_qc_rule

pytestmark = pytest.mark.django_db


def test_operator_can_read_the_rule_catalogue(operator_user, tm_user):
    build_qc_rule(actor=tm_user)

    response = auth_client(operator_user).get("/api/rules/qc")

    assert response.status_code == 200
    assert response.json()["count"] == 1


def test_operator_cannot_create_a_draft(operator_user):
    response = auth_client(operator_user).post(
        "/api/rules/qc",
        {
            "rule_set_code": "OP-1",
            "qc_type": "crm_recovery",
            "comparison_basis": "percent_of_certified",
            "unit": "%",
            "upper_limit": "110",
        },
        format="json",
    )

    assert response.status_code == 403
    assert not QcRuleVersion.objects.filter(rule_set_code="OP-1").exists()
    assert SecurityEvent.objects.filter(
        actor=operator_user, action=SecurityEvent.Action.PERMISSION_DENIED
    ).exists()


def test_operator_cannot_edit_a_draft(operator_user, tm_user):
    method = build_method(actor=tm_user)

    response = auth_client(operator_user).patch(
        f"/api/rules/methods/{method.pk}", {"method_name": "تغییر غیرمجاز"}, format="json"
    )

    assert response.status_code == 403
    method.refresh_from_db()
    assert method.method_name != "تغییر غیرمجاز"


def test_operator_cannot_retire_or_create_a_draft_from_an_approved_rule(tm_user, tm2_user, operator_user):
    rule = build_qc_rule(actor=tm_user)
    auth_client(tm2_user).post(f"/api/rules/qc/{rule.pk}/approve", {}, format="json")

    retire = auth_client(operator_user).post(f"/api/rules/qc/{rule.pk}/retire", {}, format="json")
    copy = auth_client(operator_user).post(f"/api/rules/qc/{rule.pk}/new-draft", {}, format="json")

    assert retire.status_code == 403
    assert copy.status_code == 403
