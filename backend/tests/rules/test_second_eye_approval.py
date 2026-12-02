"""FR-013 / FR-014 — approval needs a second person; only an admin may override."""
from __future__ import annotations

import pytest

from apps.accounts.models import SecurityEvent
from apps.rules import services
from apps.rules.models import RuleApprovalEvent

from ..accounts.helpers import auth_client
from ..fixtures.hypothetical_rules import build_qc_rule

pytestmark = pytest.mark.django_db


def test_creator_cannot_approve_their_own_rule(tm_user):
    rule = build_qc_rule(actor=tm_user, rule_set_code="CRM-EYE")

    response = auth_client(tm_user).post(f"/api/rules/qc/{rule.pk}/approve", {}, format="json")

    assert response.status_code == 403
    assert response.json()["code"] == "second_eye_rejected"
    rule.refresh_from_db()
    assert rule.status == "draft"
    assert SecurityEvent.objects.filter(
        action=SecurityEvent.Action.SECOND_EYE_REJECTED, actor=tm_user
    ).exists()


def test_another_technical_manager_approves_without_an_override(tm_user, tm2_user):
    rule = build_qc_rule(actor=tm_user, rule_set_code="CRM-EYE2")

    response = auth_client(tm2_user).post(f"/api/rules/qc/{rule.pk}/approve", {}, format="json")

    assert response.status_code == 200, response.content
    assert RuleApprovalEvent.objects.filter(action="second_eye_override").count() == 0


def test_admin_override_without_a_reason_is_refused(rule_admin):
    # The admin created this version, so approving it needs an explicit override.
    rule = build_qc_rule(actor=rule_admin, rule_set_code="CRM-EYE3")

    response = auth_client(rule_admin).post(
        f"/api/rules/qc/{rule.pk}/approve", {}, format="json"
    )

    assert response.status_code == 403
    assert response.json()["code"] == "second_eye_rejected"
    rule.refresh_from_db()
    assert rule.status == "draft"


def test_admin_override_with_a_reason_is_accepted_and_recorded(rule_admin):
    rule = build_qc_rule(actor=rule_admin, rule_set_code="CRM-EYE4")

    response = auth_client(rule_admin).post(
        f"/api/rules/qc/{rule.pk}/approve",
        {"override_reason": "مسئول فنی در مرخصی است؛ تأیید موقت مدیر"},
        format="json",
    )

    assert response.status_code == 200, response.content
    rule.refresh_from_db()
    assert rule.status == "approved"
    override = RuleApprovalEvent.objects.get(action="second_eye_override")
    assert "مرخصی" in override.note
    assert override.actor_username == "ruleadmin"


def test_creator_and_approver_are_always_kept_separate(tm_user, tm2_user):
    rule = build_qc_rule(actor=tm_user, rule_set_code="CRM-EYE5")

    services.approve_version(rule, tm2_user)

    rule.refresh_from_db()
    assert rule.created_by_id == tm_user.pk
    assert rule.approved_by_id == tm2_user.pk
    assert rule.created_by_id != rule.approved_by_id
