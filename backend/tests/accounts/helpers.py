"""Test helpers for role-based access (009).

No real laboratory account is ever created: these are synthetic users with a
throw-away password that only exists inside the test run.
"""
from __future__ import annotations

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APIClient

from apps.accounts.roles import ROLE_OPERATOR, ensure_roles_exist

TEST_PASSWORD = "test-only-password"


def grant(user, role: str):
    """Assign one fixed role directly, bypassing the audited service."""
    ensure_roles_exist()
    user.groups.add(Group.objects.get(name=role))
    return user


def make_user(
    username: str,
    *,
    role: str | None = ROLE_OPERATOR,
    is_active: bool = True,
    password: str = TEST_PASSWORD,
):
    """Create a synthetic user, optionally holding one role."""
    user = get_user_model().objects.create_user(
        username=username, password=password, is_active=is_active
    )
    if role:
        grant(user, role)
    return user


def auth_client(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user)
    return client
