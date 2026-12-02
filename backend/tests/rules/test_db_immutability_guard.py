"""T031 — a raw UPDATE/DELETE on a locked version is refused by PostgreSQL."""
from __future__ import annotations

import pytest
from django.db import DatabaseError, connection, transaction

from apps.rules import services

from ..fixtures.hypothetical_rules import build_method, build_qc_rule

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.skipif(
        connection.vendor != "postgresql",
        reason="the immutability trigger exists only on PostgreSQL",
    ),
]


def _raw(sql: str, pk: int) -> None:
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute(sql, [pk])


def test_raw_update_of_an_approved_method_is_refused(tm_user, tm2_user):
    method = build_method(actor=tm_user)
    services.approve_version(method, tm2_user)

    with pytest.raises(DatabaseError):
        _raw("UPDATE rules_methodversion SET note = 'tampered' WHERE id = %s", method.pk)


def test_raw_update_of_an_approved_qc_rule_is_refused(tm_user, tm2_user):
    rule = build_qc_rule(actor=tm_user, rule_set_code="CRM-LOCK")
    services.approve_version(rule, tm2_user)

    with pytest.raises(DatabaseError):
        _raw("UPDATE rules_qcruleversion SET upper_limit = 999 WHERE id = %s", rule.pk)


def test_raw_delete_of_a_locked_version_is_refused(tm_user, tm2_user):
    method = build_method(actor=tm_user)
    services.approve_version(method, tm2_user)

    with pytest.raises(DatabaseError):
        _raw("DELETE FROM rules_methodversion WHERE id = %s", method.pk)


def test_the_lock_allows_the_forward_retirement(tm_user, tm2_user):
    method = build_method(actor=tm_user)
    services.approve_version(method, tm2_user)

    services.retire_version(method, tm2_user, "جایگزین شد")

    method.refresh_from_db()
    assert method.status == "retired"
