"""Official PDF endpoints (021): render, list and download with permission."""
from __future__ import annotations

from pathlib import Path

from django.http import FileResponse, Http404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanApproveVersion, CanUseImports

from ..models import PdfReport, PdfTemplate, ReportDownloadEvent, ReportVersion
from ..services.pdf import PdfError, issue_pdf


def _get_report(pk: int) -> ReportVersion:
    report = ReportVersion.objects.select_related("result_set", "issued_by").filter(pk=pk).first()
    if report is None:
        raise Http404
    return report


def _payload(pdf: PdfReport) -> dict:
    return {
        "id": pdf.pk,
        "report": pdf.report_version_id,
        "report_number": pdf.report_version.report_number,
        "revision": pdf.report_version.revision,
        "file_name": pdf.file_name,
        "file_sha256": pdf.file_sha256,
        "page_count": pdf.page_count,
        "is_official": pdf.is_official,
        "label": "گزارش رسمی" if pdf.is_official else "پیش‌نویس",
        "issued_by": getattr(pdf.issued_by, "username", None),
        "created_at": pdf.created_at.isoformat(),
        "download_url": f"/api/reporting/reports/pdf/{pdf.pk}/download/",
    }


class PdfReportView(APIView):
    """``GET`` lists the PDFs of one report version; ``POST`` renders the first one."""

    def get_permissions(self):
        if self.request.method == "POST":
            return [CanApproveVersion()]
        return [CanUseImports()]

    def get(self, request, pk: int):
        report = _get_report(pk)
        rows = list(report.pdfs.select_related("issued_by").order_by("-created_at", "-id"))
        return Response({"count": len(rows), "items": [_payload(row) for row in rows]})

    def post(self, request, pk: int):
        report = _get_report(pk)
        template = None
        template_id = request.data.get("template")
        if template_id:
            template = PdfTemplate.objects.filter(pk=template_id).first()
            if template is None:
                raise Http404
        try:
            pdf = issue_pdf(report, actor=request.user, template=template)
        except PdfError as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_409_CONFLICT,
            )
        response = Response(_payload(pdf), status=status.HTTP_201_CREATED)
        response["X-Pdf-Sha256"] = pdf.file_sha256
        return response


class PdfDownload(APIView):
    """Serve the stored PDF from private storage and record the download."""

    permission_classes = (CanUseImports,)

    def get(self, request, pk: int):
        pdf = PdfReport.objects.select_related("report_version").filter(pk=pk).first()
        if pdf is None:
            raise Http404
        path = Path(pdf.file_path) if pdf.file_path else None
        if path is None or not path.exists():
            return Response(
                {"code": "file_missing", "detail": "فایل PDF در انبار خصوصی یافت نشد."},
                status=status.HTTP_410_GONE,
            )
        ReportDownloadEvent.objects.create(
            report=pdf.report_version,
            file_kind=ReportDownloadEvent.FileKind.PDF,
            actor=request.user if request.user.is_authenticated else None,
        )
        return FileResponse(
            open(path, "rb"), content_type="application/pdf", filename=pdf.file_name
        )


__all__ = ["PdfDownload", "PdfReportView"]
