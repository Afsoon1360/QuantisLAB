"""021 — official Persian PDF from an issued report version."""
from __future__ import annotations

import hashlib

import pytest

from apps.reporting.models import PdfReport, ReportVersion
from apps.reporting.services import issue_report
from apps.reporting.services.pdf import (
    PdfError,
    issue_pdf,
    render_pdf,
    shape,
)
from tests.accounts.helpers import make_user
from tests.fixtures.report_data import make_report_data

pytestmark = pytest.mark.django_db


def _issued(tmp_path, settings, *, username="pdf-tm"):
    settings.MEDIA_ROOT = tmp_path
    manager = make_user(username, role="technical_manager")
    data = make_report_data()
    report = issue_report(result_set=data.result_set, actor=manager)
    return report, manager


def test_persian_text_is_shaped_with_presentation_forms():
    shaped = shape("گزارش نتایج آزمایشگاه")

    assert shaped != "گزارش نتایج آزمایشگاه"
    # U+FE70..U+FEFF are the Arabic presentation forms the font draws.
    assert any(0xFE70 <= ord(character) <= 0xFEFF for character in shaped)


def test_pdf_is_built_with_the_local_font(tmp_path, settings):
    report, _manager = _issued(tmp_path, settings)

    data, pages = render_pdf(report)

    assert data.startswith(b"%PDF-")
    assert pages >= 1
    # The local TTF is embedded, so the file name of the font appears in the PDF.
    assert b"Vazirmatn" in data


def test_stored_pdf_keeps_its_hash(tmp_path, settings):
    report, manager = _issued(tmp_path, settings, username="pdf-tm2")

    pdf = issue_pdf(report, actor=manager)

    stored = open(pdf.file_path, "rb").read()
    assert pdf.file_sha256 == hashlib.sha256(stored).hexdigest()
    assert pdf.page_count >= 1
    assert PdfReport.objects.count() == 1


def test_missing_font_stops_the_render(tmp_path, settings):
    report, manager = _issued(tmp_path, settings, username="pdf-tm3")
    settings.REPORT_PDF_FONT_FILE = str(tmp_path / "missing-font.ttf")

    with pytest.raises(PdfError) as excinfo:
        issue_pdf(report, actor=manager)

    assert excinfo.value.code == "font_missing"
    assert PdfReport.objects.count() == 0


def test_draft_report_is_refused(tmp_path, settings):
    report, _manager = _issued(tmp_path, settings, username="pdf-tm4")
    draft = ReportVersion.objects.create(
        result_set=report.result_set,
        report_number="SYN-RPT-DRAFT",
        revision=1,
        kind=ReportVersion.Kind.CUSTOMER,
        status=ReportVersion.Status.DRAFT,
    )

    with pytest.raises(PdfError) as excinfo:
        render_pdf(draft)

    assert excinfo.value.code == "report_not_published"


def test_report_without_approved_results_is_refused(tmp_path, settings):
    report, _manager = _issued(tmp_path, settings, username="pdf-tm5")
    from apps.reporting.models import ResultVersion

    for row in ResultVersion.objects.filter(
        result__source_file=report.result_set.source_file
    ):
        row.status = ResultVersion.Status.DRAFT
        row.save(update_fields=["status"])

    with pytest.raises(PdfError) as excinfo:
        render_pdf(report)

    assert excinfo.value.code == "no_approved_results"
