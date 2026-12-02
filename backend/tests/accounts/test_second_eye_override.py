"""FR-005 — only an admin may break the second-eye rule, and only with a reason."""
from __future__ import annotations

import pytest

from apps.accounts.models import SecurityEvent
from apps.accounts.services import AccountsError, override_second_eye

pytestmark = pytest.mark.django_db


def test_technical_manager_cannot_override(technical_manager_user):
    with pytest.raises(AccountsError) as excinfo:
        override_second_eye(technical_manager_user.pk, technical_manager_user, "دلیل")

    assert excinfo.value.code == "not_admin"
    assert SecurityEvent.objects.get().action == SecurityEvent.Action.PERMISSION_DENIED


def test_admin_without_a_reason_is_rejected(admin_user):
    with pytest.raises(AccountsError) as excinfo:
        override_second_eye(admin_user.pk, admin_user, "   ")

    assert excinfo.value.code == "reason_required"
    assert SecurityEvent.objects.count() == 1


def test_admin_with_a_reason_is_accepted_and_recorded(admin_user):
    event = override_second_eye(admin_user.pk, admin_user, "تأخیر مسئول فنی؛ تأیید موقت")

    event.refresh_from_db()
    assert event.action == SecurityEvent.Action.SECOND_EYE_OVERRIDE
    assert event.detail["reason"] == "تأخیر مسئول فنی؛ تأیید موقت"
    assert event.actor_username == "admin1"
    assert event.detail["created_by_id"] == admin_user.pk
