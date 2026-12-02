"""A26 — a limit change is a new approved version; the old version stays intact."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.rules import services

from ..fixtures.hypothetical_rules import build_qc_rule

pytestmark = pytest.mark.django_db


def test_new_version_is_created_and_the_old_one_keeps_its_limit(tm_user, tm2_user):
    rule = build_qc_rule(actor=tm_user, rule_set_code="CRM-REC", upper_limit="110")
    services.approve_version(rule, tm2_user, "تأیید اولیه")

    draft = services.create_draft_from(rule, actor=tm2_user, note="تغییر حد بالا")
    draft.upper_limit = Decimal("105")
    draft.save()
    services.approve_version(draft, tm_user, "تأیید نسخهٔ دوم")

    rule.refresh_from_db()
    draft.refresh_from_db()
    assert (rule.version_number, rule.status) == (1, "approved")
    assert rule.upper_limit == Decimal("110")
    assert (draft.version_number, draft.status) == (2, "approved")
    assert draft.upper_limit == Decimal("105")
    assert draft.source_version_id == rule.pk


def test_approved_version_cannot_be_edited_in_place(tm_user, tm2_user):
    rule = build_qc_rule(actor=tm_user, rule_set_code="CRM-REC2")
    services.approve_version(rule, tm2_user)
    rule.refresh_from_db()

    rule.upper_limit = Decimal("120")
    with pytest.raises(ValueError) as excinfo:
        rule.save()

    assert "قابل ویرایش نیست" in str(excinfo.value)


def test_bulk_update_and_delete_paths_are_closed(tm_user):
    rule = build_qc_rule(actor=tm_user, rule_set_code="CRM-REC3")

    with pytest.raises(ValueError):
        type(rule).objects.filter(pk=rule.pk).update(upper_limit=Decimal("1"))
    with pytest.raises(ValueError):
        type(rule).objects.filter(pk=rule.pk).delete()
    with pytest.raises(ValueError):
        rule.delete()


def test_old_version_keeps_its_approval_event(tm_user, tm2_user):
    rule = build_qc_rule(actor=tm_user, rule_set_code="CRM-REC4")
    services.approve_version(rule, tm2_user, "اول")
    services.create_draft_from(rule, actor=tm2_user)

    rule.refresh_from_db()
    assert rule.approval_events.filter(action="approved").count() == 1
    assert rule.approval_events.first().note == "اول"
