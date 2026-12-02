"""FR-009 — an inactive account holds no access even with a valid role."""
from __future__ import annotations

import pytest

from apps.accounts.models import SecurityEvent
from apps.accounts.permissions import CanApproveVersion, CanUseImports
from apps.accounts.roles import ROLE_ADMIN, has_capability, has_role
from rest_framework.test import APIRequestFactory

from .helpers import auth_client, make_user

pytestmark = pytest.mark.django_db


def test_inactive_operator_is_denied_the_import_api():
    user = make_user("retired", role="operator", is_active=False)

    response = auth_client(user).get("/api/imports/files")

    assert response.status_code == 403
    assert SecurityEvent.objects.filter(actor=user).exists()


def test_inactive_admin_is_denied_the_user_list():
    user = make_user("retiredadmin", role=ROLE_ADMIN, is_active=False)

    response = auth_client(user).get("/api/accounts/users")

    assert response.status_code == 403


def test_inactive_user_holds_no_capability_or_role():
    user = make_user("retired2", role="technical_manager", is_active=False)

    assert has_role(user, "technical_manager") is False
    assert has_capability(user, "rules.approve") is False


def test_permission_classes_reject_the_inactive_user_directly():
    user = make_user("retired3", role="technical_manager", is_active=False)
    request = APIRequestFactory().get("/api/imports/files")
    request.user = user

    assert CanUseImports().has_permission(request, None) is False
    assert CanApproveVersion().has_permission(request, None) is False
