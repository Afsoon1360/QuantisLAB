"""Report API: permissions, download logging and refusal codes (006 T020, FR-009)."""
from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from apps.reporting.models import ReportVersion
from apps.reporting.services import issue_report
from tests.accounts.helpers import make_user
from tests.fixtures.report_data import make_report_data

pytestmark = pytest.mark.django_db


def _client(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def test_operator_cannot_create_a_result_version():
    data = make_report_data()
    operator = make_user("api-operator", role="operator")

    response = _client(operator).post(
        f"/api/reporting/results/{data.result.pk}/versions/",
        {"value": "9.90", "reason": "دستکاری"},
        format="json",
    )

    assert response.status_code == 403


def test_technical_manager_can_change_with_a_reason():
    data = make_report_data()
    manager = make_user("api-manager", role="technical_manager")

    response = _client(manager).post(
        f"/api/reporting/results/{data.result.pk}/versions/",
        {"value": "9.90", "reason": "بازبینی مستند"},
        format="json",
    )

    assert response.status_code == 201
    assert response.json()["version_no"] == 2


def test_report_download_is_logged(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    manager = make_user("api-manager2", role="technical_manager")
    report = issue_report(result_set=make_report_data().result_set, actor=manager)

    response = _client(manager).get(f"/api/reporting/reports/{report.pk}/download/")

    assert response.status_code == 200
    assert report.downloads.count() == 1
    assert report.downloads.first().actor_id == manager.pk


def test_anonymous_download_is_refused():
    # 011 FR-002: an absent session answers 401 (not 403) on every API path.
    response = APIClient().get("/api/reporting/reports/1/download/")

    assert response.status_code == 401


def test_missing_report_file_is_reported(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    manager = make_user("api-manager3", role="technical_manager")
    report = issue_report(result_set=make_report_data().result_set, actor=manager)
    import os

    os.remove(report.file_path)

    response = _client(manager).get(f"/api/reporting/reports/{report.pk}/download/")

    assert response.status_code == 410
    assert response.json()["code"] == "file_missing"


def test_preview_does_not_store_a_report(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    manager = make_user("api-manager4", role="technical_manager")
    data = make_report_data()

    response = _client(manager).get(f"/api/reporting/result-sets/{data.result_set.pk}/preview/")

    assert response.status_code == 200
    assert report_count() == 0


def report_count() -> int:
    return ReportVersion.objects.count()
