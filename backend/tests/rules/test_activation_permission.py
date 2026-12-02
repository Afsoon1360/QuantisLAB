"""A34 — approval is limited to the scientific role and refusals are recorded."""
from __future__ import annotations

import pytest

from apps.accounts.models import SecurityEvent

from ..accounts.helpers import auth_client, make_user
from ..fixtures.hypothetical_rules import build_method, build_qc_rule

pytestmark = pytest.mark.django_db


def test_operator_cannot_approve_a_rule(operator_user):
    rule = build_qc_rule(actor=make_user("author", role="technical_manager"))

    response = auth_client(operator_user).post(f"/api/rules/qc/{rule.pk}/approve", {}, format="json")

    assert response.status_code == 403
    rule.refresh_from_db()
    assert rule.status == "draft"
    assert SecurityEvent.objects.filter(
        actor=operator_user, action=SecurityEvent.Action.PERMISSION_DENIED
    ).exists()


def test_operator_cannot_activate_a_method(tm_user, operator_user):
    method = build_method(actor=tm_user)

    response = auth_client(operator_user).post(
        f"/api/rules/methods/{method.pk}/execution-mode",
        {"mode": "approved_auto"},
        format="json",
    )

    assert response.status_code == 403
    method.refresh_from_db()
    assert method.execution_mode == "off"


def test_user_without_any_role_is_denied(roleless_user):
    method = build_method()

    response = auth_client(roleless_user).post(f"/api/rules/methods/{method.pk}/approve", {}, format="json")

    assert response.status_code == 403


def test_technical_manager_can_approve(tm_user, tm2_user):
    rule = build_qc_rule(actor=tm_user)

    response = auth_client(tm2_user).post(f"/api/rules/qc/{rule.pk}/approve", {}, format="json")

    assert response.status_code == 200, response.content
    assert response.json()["status"] == "approved"
