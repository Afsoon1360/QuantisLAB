"""T032 — the approval trail is append-only in code and read-only in the admin."""
from __future__ import annotations

import pytest
from django.contrib import admin

from apps.rules import services
from apps.rules.admin import RuleApprovalEventAdmin
from apps.rules.models import ImmutableVersionError, RuleApprovalEvent

pytestmark = pytest.mark.django_db


def test_event_rows_cannot_be_rewritten_or_deleted(tm_user):
    services.create_method_draft(actor=tm_user, method_code="ICP-EV")
    event = RuleApprovalEvent.objects.get()

    event.note = "تغییر یافته"
    with pytest.raises(ImmutableVersionError):
        event.save()
    with pytest.raises(ImmutableVersionError):
        event.delete()

    event.refresh_from_db()
    assert event.note == ""
    assert RuleApprovalEvent.objects.count() == 1


def test_admin_is_read_only():
    model_admin = RuleApprovalEventAdmin(RuleApprovalEvent, admin.site)

    assert model_admin.has_add_permission(request=None) is False
    assert model_admin.has_change_permission(request=None) is False
    assert model_admin.has_delete_permission(request=None) is False
    assert "action" in model_admin.readonly_fields


def test_approval_creates_a_new_row_instead_of_touching_the_old_one(tm_user, tm2_user):
    method = services.create_method_draft(actor=tm_user, method_code="ICP-EV2")
    services.approve_version(method, tm2_user, "تأیید")

    actions = list(
        RuleApprovalEvent.objects.values_list("action", flat=True).order_by("id")
    )
    assert actions == ["submitted", "approved"]
