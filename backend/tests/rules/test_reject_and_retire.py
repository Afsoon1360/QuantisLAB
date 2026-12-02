"""T033 — reject and retire are recorded transitions (FR-009)."""
from __future__ import annotations

import pytest

from apps.rules import services
from apps.rules.models import RuleApprovalEvent

from ..fixtures.hypothetical_rules import build_method, build_qc_rule

pytestmark = pytest.mark.django_db


def test_reject_keeps_the_version_as_a_draft_and_records_the_event(tm_user):
    rule = build_qc_rule(actor=tm_user, rule_set_code="CRM-REJ")

    event = services.reject_version(rule, tm_user, "حد واحد ندارد")

    rule.refresh_from_db()
    assert rule.status == "draft"
    assert event.action == RuleApprovalEvent.Action.REJECTED
    assert event.note == "حد واحد ندارد"
    assert event.actor_username == "tm1"


def test_an_approved_version_cannot_be_rejected(tm_user, tm2_user):
    rule = build_qc_rule(actor=tm_user, rule_set_code="CRM-REJ2")
    services.approve_version(rule, tm2_user)

    with pytest.raises(services.RulesError) as excinfo:
        services.reject_version(rule, tm2_user, "دیر شد")

    assert excinfo.value.code == "invalid_transition"


def test_retire_an_approved_method(tm_user, tm2_user):
    method = build_method(actor=tm_user)
    services.approve_version(method, tm2_user)

    retired = services.retire_version(method, tm2_user, "روش جدید جایگزین شد")

    assert retired.status == "retired"
    assert retired.retired_at is not None
    assert retired.approval_events.filter(action="retired").count() == 1
    assert services.resolve_active_method("HYP-METHOD") is None


def test_a_draft_cannot_be_retired(tm_user):
    method = build_method(actor=tm_user)

    with pytest.raises(services.RulesError) as excinfo:
        services.retire_version(method, tm_user, "")

    assert excinfo.value.code == "invalid_transition"


def test_retired_version_stays_readable(tm_user, tm2_user):
    method = build_method(actor=tm_user)
    services.approve_version(method, tm2_user)
    services.retire_version(method, tm2_user)

    from apps.rules.models import MethodVersion

    assert MethodVersion.objects.filter(pk=method.pk).exists()
    assert MethodVersion.objects.get(pk=method.pk).status == "retired"
