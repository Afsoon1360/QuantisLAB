"""Report collection permissions and immutable previous revisions (014 T016/T017)."""
from __future__ import annotations

import hashlib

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


def test_operator_cannot_issue_a_report(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    data = make_report_data()
    operator = make_user("reports-operator", role="operator")

    response = _client(operator).post(
        "/api/reports/", {"result_set": data.result_set.pk, "kind": "internal"}, format="json"
    )

    assert response.status_code == 403


def test_manager_issues_a_report_and_list_shows_it(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    data = make_report_data()
    manager = make_user("reports-manager", role="technical_manager")

    created = _client(manager).post(
        "/api/reports/", {"result_set": data.result_set.pk, "kind": "customer"}, format="json"
    )

    assert created.status_code == 201
    listing = _client(manager).get("/api/reports/").json()
    entry = listing["reports"][0]
    assert entry["kind_label"] == "مشتری"
    assert entry["status_label"] == "منتشرشده"
    assert entry["issued_by"] == "reports-manager"
    assert entry["download_url"] == f"/api/reports/{entry['id']}/download/"


def test_user_without_import_view_cannot_download(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    manager = make_user("reports-issuer", role="technical_manager")
    report = issue_report(result_set=make_report_data().result_set, actor=manager)
    nobody = make_user("reports-nobody", role=None)

    response = _client(nobody).get(f"/api/reports/{report.pk}/download/")

    assert response.status_code == 403


def test_previous_revision_stays_downloadable_and_unchanged(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    manager = make_user("reports-revisions", role="technical_manager")
    data = make_report_data()

    first = issue_report(result_set=data.result_set, actor=manager, report_number="RPT-SYN-1")
    first_digest = hashlib.sha256(open(first.file_path, "rb").read()).hexdigest()
    second = issue_report(result_set=data.result_set, actor=manager, report_number="RPT-SYN-1")

    assert (first.revision, second.revision) == (1, 2)
    assert first.file_sha256 == first_digest
    assert first.file_sha256 != second.file_sha256 or first.file_path != second.file_path
    stored = ReportVersion.objects.get(pk=first.pk)
    assert stored.file_sha256 == first_digest

    response = _client(manager).get(f"/api/reports/{first.pk}/download/")

    assert response.status_code == 200
    assert stored.downloads.count() == 1
