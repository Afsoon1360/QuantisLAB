"""FR-001 / FR-003 / A34 — every role grants exactly its documented capabilities."""
from __future__ import annotations

import pytest
from rest_framework.test import APIRequestFactory

from apps.accounts.models import SecurityEvent
from apps.accounts.permissions import CanApproveVersion, CanManageAccounts
from apps.accounts.roles import (
    CAPABILITY_ACCOUNTS_MANAGE,
    CAPABILITY_IMPORT_UPLOAD,
    CAPABILITY_IMPORT_VIEW,
    CAPABILITY_RESULTS_APPROVE,
    CAPABILITY_RULES_APPROVE,
    CAPABILITY_SAMPLES_DEVICE_LIST,
    CAPABILITY_SAMPLES_RECEIVE,
    CAPABILITY_SAMPLES_VIEW,
    capabilities_for_user,
    has_capability,
)

pytestmark = pytest.mark.django_db


def test_operator_can_upload_and_view_but_not_approve(operator_user):
    capabilities = capabilities_for_user(operator_user)

    assert capabilities == {
        CAPABILITY_IMPORT_VIEW,
        CAPABILITY_IMPORT_UPLOAD,
        CAPABILITY_SAMPLES_VIEW,
        CAPABILITY_SAMPLES_RECEIVE,
        CAPABILITY_SAMPLES_DEVICE_LIST,
    }
    assert not has_capability(operator_user, CAPABILITY_RULES_APPROVE)
    assert not has_capability(operator_user, CAPABILITY_RESULTS_APPROVE)
    assert not has_capability(operator_user, CAPABILITY_ACCOUNTS_MANAGE)


def test_technical_manager_approves_rules_and_results(technical_manager_user):
    assert has_capability(technical_manager_user, CAPABILITY_RULES_APPROVE)
    assert has_capability(technical_manager_user, CAPABILITY_RESULTS_APPROVE)
    assert not has_capability(technical_manager_user, CAPABILITY_ACCOUNTS_MANAGE)


def test_admin_holds_every_capability(admin_user):
    capabilities = capabilities_for_user(admin_user)

    assert CAPABILITY_ACCOUNTS_MANAGE in capabilities
    assert CAPABILITY_RULES_APPROVE in capabilities
    assert CAPABILITY_IMPORT_UPLOAD in capabilities


def test_can_approve_version_denies_the_operator(operator_user):
    request = APIRequestFactory().post("/api/rules/1/approve")
    request.user = operator_user

    assert CanApproveVersion().has_permission(request, None) is False


def test_can_approve_version_allows_the_technical_manager(technical_manager_user):
    request = APIRequestFactory().post("/api/rules/1/approve")
    request.user = technical_manager_user

    assert CanApproveVersion().has_permission(request, None) is True


def test_operator_cannot_manage_accounts_over_http(operator_user, admin_user):
    from .helpers import auth_client

    response = auth_client(operator_user).post(
        f"/api/accounts/users/{admin_user.pk}/roles",
        {"role": "technical_manager", "action": "grant", "reason": "test"},
        format="json",
    )

    # The permission layer refuses before the view runs, so the role change never
    # reaches the audited service.
    assert response.status_code == 403
    assert SecurityEvent.objects.filter(
        action=SecurityEvent.Action.PERMISSION_DENIED, actor=operator_user
    ).exists()


def test_can_manage_accounts_denies_a_roleless_user(roleless_user):
    request = APIRequestFactory().get("/api/accounts/users")
    request.user = roleless_user

    assert CanManageAccounts().has_permission(request, None) is False
