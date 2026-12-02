"""FR-006 / SC-003 — role changes happen only through the audited service."""
from __future__ import annotations

import pytest

from apps.accounts.models import RoleAssignmentEvent, SecurityEvent
from apps.accounts.roles import ROLE_OPERATOR, ROLE_TECHNICAL_MANAGER, roles_for_user
from apps.accounts.services import AccountsError, assign_role, revoke_role

from .helpers import auth_client, make_user

pytestmark = pytest.mark.django_db


def test_admin_grants_a_role_and_one_event_is_stored(admin_user):
    target = make_user("analyst", role=None)

    event = assign_role(target, ROLE_TECHNICAL_MANAGER, admin_user, "نیاز به تأیید قواعد")

    assert event.action == RoleAssignmentEvent.Action.GRANTED
    assert event.role == ROLE_TECHNICAL_MANAGER
    assert event.actor_username == "admin1"
    assert event.reason == "نیاز به تأیید قواعد"
    assert roles_for_user(target) == [ROLE_TECHNICAL_MANAGER]
    assert RoleAssignmentEvent.objects.count() == 1


def test_admin_revokes_a_role_and_one_event_is_stored(admin_user, operator_user):
    event = revoke_role(operator_user, ROLE_OPERATOR, admin_user, "پایان همکاری")

    assert event.action == RoleAssignmentEvent.Action.REVOKED
    assert roles_for_user(operator_user) == []


def test_regranting_a_held_role_is_a_no_op_without_an_event(admin_user, operator_user):
    assert assign_role(operator_user, ROLE_OPERATOR, admin_user, "") is None
    assert RoleAssignmentEvent.objects.count() == 0


def test_non_admin_cannot_grant(technical_manager_user):
    target = make_user("candidate", role=None)

    with pytest.raises(AccountsError) as excinfo:
        assign_role(target, ROLE_TECHNICAL_MANAGER, technical_manager_user, "دلیل")

    assert excinfo.value.code == "not_admin"
    assert roles_for_user(target) == []
    assert SecurityEvent.objects.get().action == SecurityEvent.Action.PERMISSION_DENIED


def test_unknown_role_is_rejected(admin_user):
    target = make_user("candidate2", role=None)

    with pytest.raises(AccountsError) as excinfo:
        assign_role(target, "superuser", admin_user, "")

    assert excinfo.value.code == "unknown_role"


def test_nobody_may_change_their_own_roles(admin_user):
    with pytest.raises(AccountsError) as excinfo:
        assign_role(admin_user, ROLE_OPERATOR, admin_user, "دسترسی بیشتر")

    assert excinfo.value.code == "self_role_change"
    assert SecurityEvent.objects.get().action == (
        SecurityEvent.Action.SELF_ROLE_CHANGE_REJECTED
    )


def test_admin_assigns_a_role_over_http(admin_user):
    target = make_user("viaapi", role=None)

    response = auth_client(admin_user).post(
        f"/api/accounts/users/{target.pk}/roles",
        {"role": ROLE_TECHNICAL_MANAGER, "action": "grant", "reason": "پروندهٔ آموزش"},
        format="json",
    )

    assert response.status_code == 200, response.content
    body = response.json()
    assert body["changed"] is True
    assert body["user"]["roles"] == [ROLE_TECHNICAL_MANAGER]
    assert body["event"]["action"] == RoleAssignmentEvent.Action.GRANTED


def test_http_request_with_an_unknown_role_is_a_400(admin_user):
    target = make_user("viabad", role=None)

    response = auth_client(admin_user).post(
        f"/api/accounts/users/{target.pk}/roles",
        {"role": "root", "action": "grant"},
        format="json",
    )

    assert response.status_code == 400
    assert response.json()["code"] == "unknown_role"
