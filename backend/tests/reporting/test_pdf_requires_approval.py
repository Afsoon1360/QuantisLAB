"""021 — only approved data, only authorised roles, and a logged download."""
from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from apps.reporting.models import PdfReport, ReportDownloadEvent, ReportVersion
from apps.reporting.services import issue_report
from tests.accounts.helpers import auth_client, make_user
from tests.fixtures.report_data import make_report_data

pytestmark = pytest.mark.django_db


def _issued(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    manager = make_user("pdf-api-tm", role="technical_manager")
    report = issue_report(result_set=make_report_data().result_set, actor=manager)
    return report, manager


def test_technical_manager_renders_the_pdf(tmp_path, settings):
    report, manager = _issued(tmp_path, settings)

    response = auth_client(manager).post(f"/api/reporting/reports/{report.pk}/pdf/", {}, format="json")

    assert response.status_code == 201
    body = response.json()
    assert body["report"] == report.pk
    assert body["page_count"] >= 1
    assert len(body["file_sha256"]) == 64
    assert body["download_url"].startswith("/api/reporting/reports/pdf/")
    assert response["X-Pdf-Sha256"] == body["file_sha256"]


def test_operator_cannot_render_and_anonymous_is_refused(tmp_path, settings):
    report, _manager = _issued(tmp_path, settings)
    operator = make_user("pdf-api-op", role="operator")

    assert (
        auth_client(operator).post(f"/api/reporting/reports/{report.pk}/pdf/", {}, format="json").status_code
        == 403
    )
    assert (
        APIClient().post(f"/api/reporting/reports/{report.pk}/pdf/", {}, format="json").status_code
        in (401, 403)
    )
    assert PdfReport.objects.count() == 0


def test_pdf_list_is_readable_and_empty_first(tmp_path, settings):
    report, manager = _issued(tmp_path, settings)

    listed = auth_client(manager).get(f"/api/reporting/reports/{report.pk}/pdf/")

    assert listed.status_code == 200
    assert listed.json() == {"count": 0, "items": []}


def test_download_records_the_event_and_serves_the_file(tmp_path, settings):
    report, manager = _issued(tmp_path, settings)
    created = auth_client(manager).post(f"/api/reporting/reports/{report.pk}/pdf/", {}, format="json")
    pdf_id = created.json()["id"]

    response = auth_client(manager).get(f"/api/reporting/reports/pdf/{pdf_id}/download/")

    assert response.status_code == 200
    assert response["Content-Type"].startswith("application/pdf")
    event = ReportDownloadEvent.objects.get()
    assert event.report_id == report.pk
    assert event.file_kind == ReportDownloadEvent.FileKind.PDF
    assert event.actor_id == manager.pk


def test_missing_pdf_file_answers_410(tmp_path, settings):
    report, manager = _issued(tmp_path, settings)
    pdf = PdfReport.objects.create(report_version=report, file_path=str(tmp_path / "gone.pdf"))

    response = auth_client(manager).get(f"/api/reporting/reports/pdf/{pdf.pk}/download/")

    assert response.status_code == 410
    assert response.json()["code"] == "file_missing"


def test_draft_report_is_blocked_at_the_endpoint(tmp_path, settings):
    report, manager = _issued(tmp_path, settings)
    draft = ReportVersion.objects.create(
        result_set=report.result_set,
        report_number="SYN-RPT-DRAFT2",
        revision=1,
        kind=ReportVersion.Kind.CUSTOMER,
        status=ReportVersion.Status.DRAFT,
    )

    response = auth_client(manager).post(
        f"/api/reporting/reports/{draft.pk}/pdf/", {}, format="json"
    )

    assert response.status_code == 409
    assert response.json()["code"] == "report_not_published"
