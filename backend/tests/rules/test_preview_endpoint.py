"""012 T005/T006/T013 — the preview computes, and writes absolutely nothing."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.engine.models import QcEvaluation
from apps.rules.models import QcRuleVersion, RuleApprovalEvent

from ..accounts.helpers import auth_client
from ..fixtures.hypothetical_rules import build_qc_rule

pytestmark = pytest.mark.django_db


def _counts() -> tuple[int, int, int]:
    return (
        QcEvaluation.objects.count(),
        RuleApprovalEvent.objects.count(),
        QcRuleVersion.objects.count(),
    )


def test_preview_returns_a_verdict_and_creates_no_record(tm_user):
    rule = build_qc_rule(actor=tm_user, status=QcRuleVersion.Status.DRAFT)
    before = _counts()

    response = auth_client(tm_user).post(
        "/api/rules/preview",
        {
            "rule_id": rule.pk,
            "qc_kind": "recovery",
            "unit": "%",
            "observed": "9.5",
            "reference": "10.0",
        },
        format="json",
    )

    assert response.status_code == 200, response.content
    body = response.json()
    assert body["label"] == "نمونهٔ آموزشی، نه دادهٔ آزمایشگاه"
    assert body["persisted"] is False
    assert Decimal(body["value"]) == Decimal("95")
    assert Decimal(body["criterion"]) == Decimal("110")
    assert body["passed"] is True
    assert _counts() == before

    rule.refresh_from_db()
    assert rule.status == QcRuleVersion.Status.DRAFT
    assert rule.approved_at is None


def test_preview_keeps_full_decimal_precision(tm_user):
    rule = build_qc_rule(actor=tm_user, lower_limit=None, upper_limit="110")

    response = auth_client(tm_user).post(
        "/api/rules/preview",
        {
            "rule_id": rule.pk,
            "qc_kind": "recovery",
            "unit": "%",
            "observed": "9.5238095",
            "reference": "10",
        },
        format="json",
    )

    assert response.status_code == 200, response.content
    # No rounding to a display precision: the computed Decimal is returned as-is.
    expected = Decimal(100) * Decimal("9.5238095") / Decimal("10")
    assert Decimal(response.json()["value"]) == expected


def test_changing_an_input_changes_the_preview(tm_user):
    rule = build_qc_rule(actor=tm_user, lower_limit=None, upper_limit="110")
    client = auth_client(tm_user)

    first = client.post(
        "/api/rules/preview",
        {"rule_id": rule.pk, "qc_kind": "recovery", "unit": "%", "observed": "9.5", "reference": "10"},
        format="json",
    )
    second = client.post(
        "/api/rules/preview",
        {"rule_id": rule.pk, "qc_kind": "recovery", "unit": "%", "observed": "12", "reference": "10"},
        format="json",
    )

    assert first.json()["value"] != second.json()["value"]
    assert first.json()["passed"] is True
    assert second.json()["passed"] is False
    assert second.json()["verdict"] == "review"


def test_preview_refuses_a_mismatched_unit(tm_user):
    rule = build_qc_rule(
        actor=tm_user,
        comparison_basis="absolute_concentration",
        unit="mg/L",
        lower_limit=None,
        upper_limit="0.5",
    )

    response = auth_client(tm_user).post(
        "/api/rules/preview",
        {"rule_id": rule.pk, "qc_kind": "blank", "unit": "µg/L", "observed": "0.1"},
        format="json",
    )

    assert response.status_code == 400
    assert response.json()["code"] == "unit_mismatch"
    assert "value" not in response.json()


def test_preview_refuses_a_zero_reference(tm_user):
    rule = build_qc_rule(actor=tm_user)

    response = auth_client(tm_user).post(
        "/api/rules/preview",
        {"rule_id": rule.pk, "qc_kind": "recovery", "unit": "%", "observed": "9.5", "reference": "0"},
        format="json",
    )

    assert response.status_code == 400
    assert response.json()["code"] == "reference_zero"


def test_preview_refuses_a_free_formula_field(tm_user):
    rule = build_qc_rule(actor=tm_user)

    response = auth_client(tm_user).post(
        "/api/rules/preview",
        {
            "rule_id": rule.pk,
            "qc_kind": "recovery",
            "unit": "%",
            "observed": "9.5",
            "reference": "10",
            "formula": "observed*2",
        },
        format="json",
    )

    assert response.status_code == 400
    assert response.json()["code"] == "unknown_field"


def test_an_operator_may_preview_but_not_approve(tm_user, operator_user):
    rule = build_qc_rule(actor=tm_user)

    preview = auth_client(operator_user).post(
        "/api/rules/preview",
        {"rule_id": rule.pk, "qc_kind": "recovery", "unit": "%", "observed": "9.5", "reference": "10"},
        format="json",
    )
    approve = auth_client(operator_user).post(
        f"/api/rules/qc/{rule.pk}/approve", {"note": "تلاش"}, format="json"
    )

    assert preview.status_code == 200
    assert approve.status_code == 403


def test_preview_reports_a_conflict_in_the_same_domain(tm_user, tm2_user):
    build_qc_rule(
        actor=tm2_user,
        rule_set_code="APPROVED-ONE",
        status=QcRuleVersion.Status.APPROVED,
        upper_limit="105",
    )
    draft = build_qc_rule(actor=tm_user, rule_set_code="DRAFT-TWO", upper_limit="110")

    response = auth_client(tm_user).post(
        "/api/rules/preview",
        {"rule_id": draft.pk, "qc_kind": "recovery", "unit": "%", "observed": "9.5", "reference": "10"},
        format="json",
    )

    assert response.status_code == 200, response.content
    conflicts = response.json()["conflicts"]
    assert [entry["rule_set_code"] for entry in conflicts] == ["APPROVED-ONE"]
    assert any("تعارض" in warning for warning in response.json()["warnings"])


def test_preview_of_an_unknown_rule_is_404(tm_user):
    response = auth_client(tm_user).post(
        "/api/rules/preview",
        {"rule_id": 999999, "qc_kind": "blank", "unit": "mg/L", "observed": "0.1"},
        format="json",
    )

    assert response.status_code == 404
