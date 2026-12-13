"""A10/A14 — a report keeps the limits of its own day (015 T020, FR-007)."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.reporting.services import issue_report
from apps.reporting.services.issue import IssueError
from apps.rules import limits as limit_rules
from apps.rules import services
from tests.fixtures.report_data import make_report_data

pytestmark = pytest.mark.django_db


def _snapshot_entry(report, method_version, element="Cu", kind="low_report"):
    return report.limits_snapshot["methods"][str(method_version.pk)]["elements"][
        element
    ][kind]


def test_the_report_freezes_the_limits_of_its_day(tm_user):
    data = make_report_data(low_report="0.01")

    report = issue_report(
        result_set=data.result_set, actor=tm_user, report_number="RPT-SYN-LIM"
    )

    entry = _snapshot_entry(report, data.result.method_version)
    assert Decimal(entry["value"]) == Decimal("0.01")
    assert entry["meaning_confirmed"] is False
    assert entry["label"] == limit_rules.NEUTRAL_LABEL


def test_a_later_limit_change_leaves_the_issued_report_unchanged(tm_user):
    data = make_report_data(low_report="0.01")
    method = data.result.method_version
    report = issue_report(
        result_set=data.result_set, actor=tm_user, report_number="RPT-SYN-LIM2"
    )

    draft = services.create_draft_from(method, actor=tm_user)
    limit_rules.set_limit(
        draft,
        actor=tm_user,
        element="Cu",
        limit_kind="low_report",
        value="0.50",
        unit="mg/L",
    )

    assert _snapshot_entry(report, draft.source_version)["value"] == "0.0100000000"
    assert limit_rules.limit_for(
        draft, "Cu", "low_report"
    ).value == Decimal("0.50")


def test_an_element_without_a_low_report_limit_blocks_the_issue(tm_user):
    data = make_report_data(low_report=None)

    with pytest.raises(IssueError) as excinfo:
        issue_report(
            result_set=data.result_set, actor=tm_user, report_number="RPT-SYN-LIM3"
        )

    assert excinfo.value.code == "limit_not_defined"
