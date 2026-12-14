"""021 — a new report revision never changes the PDF of the old one."""
from __future__ import annotations

import hashlib

import pytest

from apps.reporting.models import PdfReport
from apps.reporting.services import issue_report
from apps.reporting.services.pdf import issue_pdf
from tests.accounts.helpers import auth_client, make_user
from tests.fixtures.report_data import make_report_data

pytestmark = pytest.mark.django_db


def test_second_call_returns_the_same_stored_pdf(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    manager = make_user("pdf-stable-tm", role="technical_manager")
    report = issue_report(result_set=make_report_data().result_set, actor=manager)

    first = issue_pdf(report, actor=manager)
    again = issue_pdf(report, actor=manager)

    assert again.pk == first.pk
    assert PdfReport.objects.count() == 1
    assert again.file_sha256 == first.file_sha256


def test_old_pdf_keeps_its_hash_after_a_new_revision(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    manager = make_user("pdf-stable-tm2", role="technical_manager")
    data = make_report_data()
    revision_one = issue_report(
        result_set=data.result_set, actor=manager, report_number="SYN-RPT-STABLE"
    )
    pdf_one = issue_pdf(revision_one, actor=manager)
    before = open(pdf_one.file_path, "rb").read()

    revision_two = issue_report(
        result_set=data.result_set, actor=manager, report_number="SYN-RPT-STABLE"
    )
    pdf_two = issue_pdf(revision_two, actor=manager)

    assert revision_two.revision == revision_one.revision + 1
    assert pdf_two.pk != pdf_one.pk
    assert pdf_two.file_sha256 != pdf_one.file_sha256
    pdf_one.refresh_from_db()
    after = open(pdf_one.file_path, "rb").read()
    assert after == before
    assert pdf_one.file_sha256 == hashlib.sha256(before).hexdigest()


def test_second_revision_shows_its_own_revision_number(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    manager = make_user("pdf-stable-tm3", role="technical_manager")
    data = make_report_data()
    revision_one = issue_report(
        result_set=data.result_set, actor=manager, report_number="SYN-RPT-REV"
    )
    auth_client(manager).post(f"/api/reporting/reports/{revision_one.pk}/pdf/", {}, format="json")
    revision_two = issue_report(
        result_set=data.result_set, actor=manager, report_number="SYN-RPT-REV"
    )

    listed = auth_client(manager).get(f"/api/reporting/reports/{revision_one.pk}/pdf/").json()

    assert revision_two.revision == 2
    assert listed["count"] == 1
    assert listed["items"][0]["revision"] == 1
