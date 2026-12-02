"""FR-004 — the creator of a version may not approve it (second eye)."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from apps.accounts.models import SecurityEvent
from apps.accounts.services import AccountsError, assert_second_eye

from .helpers import make_user

pytestmark = pytest.mark.django_db


def test_creator_is_rejected(technical_manager_user):
    with pytest.raises(AccountsError) as excinfo:
        assert_second_eye(technical_manager_user.pk, technical_manager_user)

    assert excinfo.value.code == "second_eye_rejected"


def test_rejection_is_recorded_as_a_security_event(technical_manager_user):
    with pytest.raises(AccountsError):
        assert_second_eye(technical_manager_user.pk, technical_manager_user)

    event = SecurityEvent.objects.get()
    assert event.action == SecurityEvent.Action.SECOND_EYE_REJECTED
    assert event.detail["created_by_id"] == technical_manager_user.pk


def test_another_user_may_approve(technical_manager_user):
    other = make_user("second_manager", role="technical_manager")

    assert_second_eye(technical_manager_user.pk, other)


def test_version_object_with_created_by_id_is_supported(technical_manager_user):
    version = SimpleNamespace(pk=42, created_by_id=technical_manager_user.pk)

    with pytest.raises(AccountsError):
        assert_second_eye(version, technical_manager_user)


def test_version_without_a_recorded_creator_is_allowed(technical_manager_user):
    assert_second_eye(None, technical_manager_user)
