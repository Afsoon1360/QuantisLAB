"""FR-007 / SC-004 — the system can never be left without an active admin."""
from __future__ import annotations

import pytest

from apps.accounts.models import SecurityEvent
from apps.accounts.roles import ROLE_ADMIN, ROLE_OPERATOR, roles_for_user
from apps.accounts.services import AccountsError, active_admin_count, revoke_role

from .helpers import make_user

pytestmark = pytest.mark.django_db


def test_the_only_admin_cannot_lose_the_role(admin_user):
    assert active_admin_count() == 1

    with pytest.raises(AccountsError) as excinfo:
        revoke_role(admin_user, ROLE_ADMIN, admin_user, "خروج موقت")

    assert excinfo.value.code == "last_admin_guard"
    assert roles_for_user(admin_user) == [ROLE_ADMIN]


def test_the_guard_is_recorded(admin_user):
    with pytest.raises(AccountsError):
        revoke_role(admin_user, ROLE_ADMIN, admin_user, "")

    assert SecurityEvent.objects.get().action == SecurityEvent.Action.LAST_ADMIN_GUARD


def test_an_admin_may_be_revoked_while_another_active_admin_exists(
    admin_user,
):
    second_admin = make_user("admin2", role=ROLE_ADMIN)

    event = revoke_role(second_admin, ROLE_ADMIN, admin_user, "انتقال مسئولیت")

    assert event.action == "revoked"
    assert active_admin_count() == 1
    assert roles_for_user(second_admin) == []


def test_an_inactive_admin_does_not_count_for_the_guard(admin_user):
    make_user("admin3", role=ROLE_ADMIN, is_active=False)

    assert active_admin_count() == 1

    with pytest.raises(AccountsError) as excinfo:
        revoke_role(admin_user, ROLE_ADMIN, admin_user, "")

    assert excinfo.value.code == "last_admin_guard"
    # The operator role is untouched by a refused admin revocation.
    assert ROLE_OPERATOR not in roles_for_user(admin_user)
