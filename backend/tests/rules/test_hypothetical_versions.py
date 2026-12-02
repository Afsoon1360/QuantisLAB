"""FR-012 / T040 — a hypothetical version can never run automatically."""
from __future__ import annotations

import pytest
from django.db import IntegrityError, transaction
from django.db.models import NOT_PROVIDED

from apps.rules import services
from apps.rules.models import MethodVersion

from ..fixtures.hypothetical_rules import build_method

pytestmark = pytest.mark.django_db


def test_is_hypothetical_defaults_to_false():
    field = MethodVersion._meta.get_field("is_hypothetical")

    assert field.default is False


def test_fixture_is_labelled_as_hypothetical(tm_user):
    method = build_method(actor=tm_user)

    assert method.is_hypothetical is True
    assert "NOT LAB APPROVED" in method.method_name


def test_service_refuses_approved_auto_for_a_hypothetical_method(tm_user, tm2_user):
    method = build_method(actor=tm_user)
    services.approve_version(method, tm2_user)
    method.refresh_from_db()

    with pytest.raises(services.RulesError) as excinfo:
        services.set_execution_mode(method, tm2_user, "approved_auto")

    assert excinfo.value.code == "hypothetical_not_approved_auto"
    method.refresh_from_db()
    assert method.execution_mode == "off"


def test_database_refuses_approved_auto_for_a_hypothetical_method():
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            MethodVersion.objects.create(
                method_code="ICP-HYP-BAD",
                version_number=1,
                is_hypothetical=True,
                execution_mode="approved_auto",
                note="HYPOTHETICAL APPROVED RULE - NOT LAB APPROVED",
            )


def test_a_real_method_may_take_approved_auto_after_approval(tm_user, tm2_user):
    method = services.create_method_draft(
        actor=tm_user, method_code="ICP-REAL", is_hypothetical=False
    )
    services.approve_version(method, tm2_user)
    method.refresh_from_db()

    updated = services.set_execution_mode(method, tm2_user, "approved_auto", "تصویب شد")

    assert updated.execution_mode == "approved_auto"
    assert updated.approval_events.filter(action="execution_mode_changed").count() == 1


def test_mode_change_needs_an_approved_method(tm_user):
    method = build_method(actor=tm_user)

    with pytest.raises(services.RulesError) as excinfo:
        services.set_execution_mode(method, tm_user, "preview")

    assert excinfo.value.code == "method_not_approved"


def test_no_scientific_default_lives_in_the_model():
    from apps.rules.models import QcRuleVersion

    for name in (
        "lower_limit",
        "upper_limit",
        "concentration_floor",
        "concentration_floor_limit",
    ):
        assert QcRuleVersion._meta.get_field(name).default is NOT_PROVIDED, name
    assert QcRuleVersion._meta.get_field("unit").default is NOT_PROVIDED
    assert MethodVersion._meta.get_field("execution_mode").default == "off"
