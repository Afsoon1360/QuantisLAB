"""A32 — two approved rules in one domain with different limits block activation."""
from __future__ import annotations

import pytest

from apps.rules import services

from ..fixtures.hypothetical_rules import build_qc_rule

pytestmark = pytest.mark.django_db


def test_conflict_is_detected_before_the_second_approval(tm_user, tm2_user):
    approved = build_qc_rule(actor=tm_user, rule_set_code="CRM-A", upper_limit="110")
    services.approve_version(approved, tm2_user, "اول")
    conflicting = build_qc_rule(
        actor=tm_user, rule_set_code="CRM-B", version_number=1, upper_limit="120"
    )

    conflicts = services.detect_conflicts(conflicting)
    assert [entry["rule_set_code"] for entry in conflicts] == ["CRM-A"]

    with pytest.raises(services.RulesError) as excinfo:
        services.approve_version(conflicting, tm2_user, "دوم")

    assert excinfo.value.code == "conflicting_rules"
    conflicting.refresh_from_db()
    assert conflicting.status == "draft"


def test_identical_limits_in_the_same_domain_are_not_a_conflict(tm_user, tm2_user):
    approved = build_qc_rule(actor=tm_user, rule_set_code="CRM-C", upper_limit="110")
    services.approve_version(approved, tm2_user)
    twin = build_qc_rule(actor=tm_user, rule_set_code="CRM-D", upper_limit="110")

    assert services.detect_conflicts(twin) == []
    services.assert_no_conflicts(twin)


def test_a_different_domain_is_not_a_conflict(tm_user, tm2_user):
    approved = build_qc_rule(actor=tm_user, rule_set_code="CRM-E", element="Cu", upper_limit="110")
    services.approve_version(approved, tm2_user)
    other_element = build_qc_rule(
        actor=tm_user, rule_set_code="CRM-F", element="Pb", lower_limit=None, upper_limit="80"
    )

    assert services.detect_conflicts(other_element) == []


def test_conflict_over_http_returns_409(tm_user, tm2_user):
    from ..accounts.helpers import auth_client

    approved = build_qc_rule(actor=tm_user, rule_set_code="CRM-G", upper_limit="110")
    services.approve_version(approved, tm2_user)
    conflicting = build_qc_rule(actor=tm_user, rule_set_code="CRM-H", upper_limit="130")

    response = auth_client(tm2_user).post(
        f"/api/rules/qc/{conflicting.pk}/approve", {}, format="json"
    )

    assert response.status_code == 409
    assert response.json()["code"] == "conflicting_rules"
