"""US4 — an admin sees the user list; everyone else only sees their own roles."""
from __future__ import annotations

import pytest

from apps.accounts.models import SecurityEvent

from .helpers import auth_client, make_user

pytestmark = pytest.mark.django_db

USERS_URL = "/api/accounts/users"
ME_URL = "/api/accounts/me"


def test_admin_sees_the_user_list_with_roles(admin_user, operator_user):
    response = auth_client(admin_user).get(USERS_URL)

    assert response.status_code == 200, response.content
    body = response.json()
    usernames = {entry["username"] for entry in body["users"]}
    assert {"admin1", "operator1"} <= usernames

    entries = {entry["username"]: entry for entry in body["users"]}
    assert entries["admin1"]["roles"] == ["admin"]
    assert entries["operator1"]["roles"] == ["operator"]
    assert entries["operator1"]["is_admin"] is False


def test_operator_is_denied_the_user_list(operator_user):
    response = auth_client(operator_user).get(USERS_URL)

    assert response.status_code == 403
    assert SecurityEvent.objects.filter(actor=operator_user).exists()


def test_operator_sees_only_their_own_roles_on_me(operator_user):
    response = auth_client(operator_user).get(ME_URL)

    assert response.status_code == 200, response.content
    body = response.json()
    assert body["username"] == "operator1"
    assert body["roles"] == ["operator"]
    assert "import.view" in body["capabilities"]
    assert "accounts.manage" not in body["capabilities"]


def test_a_user_with_two_roles_lists_both(admin_user):
    user = make_user("mixed", role="operator")
    from .helpers import grant

    grant(user, "technical_manager")

    body = auth_client(user).get(ME_URL).json()

    assert body["roles"] == ["operator", "technical_manager"]
    assert body["is_admin"] is False
