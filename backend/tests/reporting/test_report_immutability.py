"""A31 — a published report file and its hash never change when results change."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.reporting.models import ImmutableReportError, ReportVersion
from apps.reporting.services import (
    create_result_version,
    issue_report,
    sha256_bytes,
)
from tests.accounts.helpers import make_user
from tests.fixtures.report_data import make_report_data

pytestmark = pytest.mark.django_db


def test_a_new_result_version_does_not_touch_the_issued_report(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    data = make_report_data()
    actor = make_user("report-tm", role="technical_manager")

    first = issue_report(result_set=data.result_set, actor=actor, report_number="RPT-0001")
    from pathlib import Path

    original_bytes = Path(first.file_path).read_bytes()
    original_digest = first.file_sha256

    create_result_version(
        result=data.result, actor=actor, value=Decimal("9.10"), reason="اصلاح پس از ارسال"
    )
    second = issue_report(result_set=data.result_set, actor=actor, report_number="RPT-0001")

    assert second.revision == 2
    assert first.file_sha256 == original_digest == sha256_bytes(original_bytes)
    assert Path(first.file_path).read_bytes() == original_bytes
    assert first.status == ReportVersion.Status.PUBLISHED


def test_a_published_report_row_is_immutable(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    report = issue_report(
        result_set=make_report_data().result_set,
        actor=make_user("report-tm2", role="technical_manager"),
    )

    report.revision = 9
    with pytest.raises(ImmutableReportError):
        report.save()


def test_report_needs_at_least_one_approved_result(tmp_path, settings):
    from apps.reporting.services import ExportError

    settings.MEDIA_ROOT = tmp_path
    data = make_report_data()
    data.version.status = "draft"
    data.version.save(update_fields=["status"])

    with pytest.raises(ExportError) as caught:
        issue_report(result_set=data.result_set, actor=None)

    assert caught.value.code == "no_approved_results"
