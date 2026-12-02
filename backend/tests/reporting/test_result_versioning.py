"""A19 — a result change needs a reason and never rewrites the previous version."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.reporting.models import ResultVersion
from apps.reporting.services import (
    ReviewError,
    approve_result_version,
    approved_value_for,
    create_result_version,
    history,
)
from tests.accounts.helpers import make_user
from tests.fixtures.report_data import make_report_data

pytestmark = pytest.mark.django_db


def test_change_without_reason_is_refused():
    data = make_report_data()
    actor = make_user("review-op", role="technical_manager")

    with pytest.raises(ReviewError) as caught:
        create_result_version(result=data.result, actor=actor, value=Decimal("9.9"), reason="  ")

    assert caught.value.code == "reason_required"
    assert data.result.versions.count() == 1


def test_change_with_reason_creates_a_new_version_and_keeps_the_old_value():
    data = make_report_data()
    actor = make_user("review-tm", role="technical_manager")

    version = create_result_version(
        result=data.result,
        actor=actor,
        value=Decimal("9.90"),
        unit="mg/L",
        reason="بازبینی دستی طبق درخواست مشتری",
    )

    assert version.version_no == 2
    assert version.status == ResultVersion.Status.DRAFT
    assert version.supersedes_id == data.version.pk
    assert version.reason.startswith("بازبینی")
    assert data.result.versions.get(version_no=1).value == Decimal("9.8000000000")


def test_an_approved_version_cannot_be_rewritten_but_can_be_superseded():
    data = make_report_data()
    actor = make_user("review-tm2", role="technical_manager")
    approve_result_version(data.version, actor)

    data.version.value = Decimal("1.00")
    with pytest.raises(ValueError):
        data.version.save()

    newer = create_result_version(
        result=data.result, actor=actor, value=Decimal("9.70"), reason="اصلاح پس از تأیید"
    )
    assert newer.version_no == 2
    assert approved_value_for(data.result) == Decimal("9.8000000000")


def test_history_is_ordered_and_complete():
    data = make_report_data()
    actor = make_user("review-tm3", role="technical_manager")
    create_result_version(result=data.result, actor=actor, value=Decimal("9.5"), reason="دوم")
    create_result_version(result=data.result, actor=actor, value=Decimal("9.4"), reason="سوم")

    rows = history(data.result)

    assert [row["version_no"] for row in rows] == [1, 2, 3]
    assert all(row["reason"] for row in rows)


def test_operator_cannot_approve_a_result_version():
    data = make_report_data()
    operator = make_user("review-op2", role="operator")

    with pytest.raises(ReviewError) as caught:
        approve_result_version(data.version, operator)

    assert caught.value.code == "forbidden"
