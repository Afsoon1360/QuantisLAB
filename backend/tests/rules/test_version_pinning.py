"""FR-011 / T039 — a run is pinned to exact approved version ids, never to "latest"."""
from __future__ import annotations

import pytest

from apps.rules import services
from apps.rules.models import VersionPin

from ..fixtures.hypothetical_rules import build_method, build_qc_rule

pytestmark = pytest.mark.django_db


def test_pin_stores_the_exact_approved_versions(tm_user, tm2_user):
    method = build_method(actor=tm_user)
    rule = build_qc_rule(actor=tm_user, rule_set_code="CRM-PIN")
    services.approve_version(method, tm2_user)
    services.approve_version(rule, tm2_user)

    pin = services.pin_versions(
        method=method,
        qc_rule=rule,
        actor=tm_user,
        subject_label="file:12",
        note="اجرای نخست",
    )

    assert pin.method_version_id == method.pk
    assert pin.qc_rule_version_id == rule.pk
    assert pin.subject_label == "file:12"
    assert VersionPin.objects.count() == 1


def test_a_draft_cannot_be_pinned(tm_user, tm2_user):
    method = build_method(actor=tm_user)
    draft_rule = build_qc_rule(actor=tm_user, rule_set_code="CRM-PIN2")
    services.approve_version(method, tm2_user)

    with pytest.raises(services.RulesError) as excinfo:
        services.pin_versions(method=method, qc_rule=draft_rule, actor=tm_user)

    assert excinfo.value.code == "version_not_approved"
    assert VersionPin.objects.count() == 0


def test_pin_keeps_pointing_at_the_old_version_after_a_new_draft(tm_user, tm2_user):
    method = build_method(actor=tm_user)
    rule = build_qc_rule(actor=tm_user, rule_set_code="CRM-PIN3")
    services.approve_version(method, tm2_user)
    services.approve_version(rule, tm2_user)
    pin = services.pin_versions(method=method, qc_rule=rule, actor=tm_user)

    services.create_draft_from(rule, actor=tm2_user)

    pin.refresh_from_db()
    assert pin.qc_rule_version_id == rule.pk
    assert pin.qc_rule_version.version_number == 1
