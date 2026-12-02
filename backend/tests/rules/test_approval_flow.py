"""US1 — a draft is not consumed; an approved version is (FR-001, SC-003)."""
from __future__ import annotations

import pytest

from apps.rules import services
from apps.rules.models import MethodVersion, RuleApprovalEvent

from ..fixtures.hypothetical_rules import add_wavelength, build_method

pytestmark = pytest.mark.django_db


def test_draft_method_is_never_resolved_for_evaluation(tm_user):
    build_method(actor=tm_user)

    assert services.resolve_active_method("HYP-METHOD") is None
    with pytest.raises(services.RulesError) as excinfo:
        services.require_active_method("HYP-METHOD")
    assert excinfo.value.code == "no_approved_method"


def test_approved_method_becomes_usable(tm_user, tm2_user):
    method = services.create_method_draft(actor=tm_user, method_code="ICP-1")
    add_wavelength(method)
    method = services.approve_version(method, tm2_user, "بازبینی و تأیید")

    active = services.require_active_method("ICP-1")

    assert active.pk == method.pk
    assert active.status == MethodVersion.Status.APPROVED
    assert active.approved_by_id == tm2_user.pk
    assert services.base_wavelength(active, "Cu").__str__() == "324.7540"


def test_approval_records_one_event_with_actor_and_note(tm_user, tm2_user):
    method = services.create_method_draft(actor=tm_user, method_code="ICP-2")
    services.approve_version(method, tm2_user, "تأیید")

    approved = RuleApprovalEvent.objects.get(action=RuleApprovalEvent.Action.APPROVED)
    assert approved.actor_username == "tm2"
    assert approved.note == "تأیید"
    assert approved.created_at is not None
    assert approved.method_version_id == method.pk


def test_only_a_draft_can_be_approved(tm_user, tm2_user):
    method = services.create_method_draft(actor=tm_user, method_code="ICP-3")
    services.approve_version(method, tm2_user)

    with pytest.raises(services.RulesError) as excinfo:
        services.approve_version(method, tm2_user)

    assert excinfo.value.code == "invalid_transition"
