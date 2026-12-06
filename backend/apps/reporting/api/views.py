"""Review and report endpoints; every refusable rule is answered with a stable code."""
from __future__ import annotations

from pathlib import Path

from django.db.models import Count
from django.http import FileResponse, Http404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanApproveVersion, CanUseImports
from apps.engine.models import ResultValue

from ..models import ExportTemplate, ReportVersion, ResultSet, ResultVersion
from ..services import (
    ExportError,
    IssueError,
    ReviewError,
    approve_result_version,
    build_workbook,
    create_result_version,
    history,
    issue_report,
)
from ..services.issue import next_revision
from .serializers import ReportRequest, ResultVersionRequest


def _get_result(pk: int) -> ResultValue:
    try:
        return ResultValue.objects.select_related("method_version").get(pk=pk)
    except ResultValue.DoesNotExist as exc:
        raise Http404 from exc


class ResultVersionList(APIView):
    permission_classes = (CanApproveVersion,)

    def get(self, request, pk: int):
        result = _get_result(pk)
        return Response(
            {
                "result": result.pk,
                "element": result.element,
                "official_value": (
                    str(result.official_value) if result.official_value is not None else None
                ),
                "versions": history(result),
            }
        )

    def post(self, request, pk: int):
        result = _get_result(pk)
        serializer = ResultVersionRequest(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            version = create_result_version(
                result=result,
                actor=request.user,
                value=serializer.validated_data.get("value"),
                unit=serializer.validated_data.get("unit"),
                reason=serializer.validated_data["reason"],
            )
        except ReviewError as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(
            {"version_no": version.version_no, "status": version.status},
            status=status.HTTP_201_CREATED,
        )


class ResultVersionApprove(APIView):
    permission_classes = (CanApproveVersion,)

    def post(self, request, pk: int, version_no: int):
        result = _get_result(pk)
        version = result.versions.filter(version_no=version_no).first()
        if version is None:
            raise Http404
        try:
            approve_result_version(version, request.user)
        except ReviewError as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_403_FORBIDDEN,
            )
        return Response({"version_no": version.version_no, "status": version.status})


class ResultSetList(APIView):
    """Result sets; ``approved_versions`` says whether a report may be issued (014)."""

    permission_classes = (CanUseImports,)

    def get(self, request):
        rows = list(ResultSet.objects.order_by("-created_at")[:200])
        file_ids = [row.source_file_id for row in rows]
        approved = dict(
            ResultVersion.objects.filter(
                status=ResultVersion.Status.APPROVED,
                result__source_file__in=file_ids,
            )
            .values("result__source_file")
            .annotate(total=Count("id"))
            .values_list("result__source_file", "total")
        )
        return Response(
            {
                "count": len(rows),
                "result_sets": [
                    {
                        "id": row.pk,
                        "label": row.label,
                        "source_file": row.source_file_id,
                        "created_at": row.created_at.isoformat(),
                        "approved_versions": approved.get(row.source_file_id, 0),
                    }
                    for row in rows
                ],
            }
        )


class ReportList(APIView):
    """Issued report versions with the labels and download link the page shows (014)."""

    permission_classes = (CanUseImports,)

    def get(self, request):
        rows = list(
            ReportVersion.objects.select_related("result_set", "issued_by").order_by(
                "-created_at", "-id"
            )[:200]
        )
        return Response(
            {
                "count": len(rows),
                "reports": [
                    {
                        "id": row.pk,
                        "report_number": row.report_number,
                        "revision": row.revision,
                        "kind": row.kind,
                        "kind_label": row.get_kind_display(),
                        "status": row.status,
                        "status_label": row.get_status_display(),
                        "file_sha256": row.file_sha256,
                        "result_set": row.result_set_id,
                        "result_set_label": row.result_set.label,
                        "issued_by": getattr(row.issued_by, "username", None),
                        "created_at": row.created_at.isoformat(),
                        "download_url": f"/api/reports/{row.pk}/download/",
                    }
                    for row in rows
                ],
            }
        )


class ReportCreate(APIView):
    permission_classes = (CanApproveVersion,)

    def post(self, request):
        serializer = ReportRequest(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        result_set = ResultSet.objects.filter(pk=data["result_set"]).first()
        if result_set is None:
            raise Http404
        template = None
        if data.get("template"):
            template = ExportTemplate.objects.filter(pk=data["template"]).first()
            if template is None:
                raise Http404
        try:
            report = issue_report(
                result_set=result_set,
                actor=request.user,
                kind=data["kind"],
                report_number=data.get("report_number") or None,
                template=template,
            )
        except (ExportError, IssueError) as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_409_CONFLICT,
            )
        except ValueError as exc:  # unknown kind reached the writer
            return Response(
                {"code": "invalid_report", "detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {
                "id": report.pk,
                "report_number": report.report_number,
                "revision": report.revision,
                "kind": report.kind,
                "file_sha256": report.file_sha256,
            },
            status=status.HTTP_201_CREATED,
        )


class ReportPreview(APIView):
    """Build the file in memory for the reviewer; nothing is stored (A28-style preview)."""

    permission_classes = (CanApproveVersion,)

    def get(self, request, pk: int):
        result_set = ResultSet.objects.filter(pk=pk).first()
        if result_set is None:
            raise Http404
        kind = request.query_params.get("kind", ReportVersion.Kind.CUSTOMER)
        try:
            data = build_workbook(result_set, kind=kind)
        except ExportError as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_409_CONFLICT,
            )
        response = FileResponse(
            iter([data]),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=f"preview-{result_set.pk}.xlsx",
        )
        response["X-Report-Revision"] = str(next_revision(result_set, f"RPT-{result_set.pk:04d}"))
        return response


class ReportDownload(APIView):
    permission_classes = (CanUseImports,)

    def get(self, request, pk: int):
        report = ReportVersion.objects.filter(pk=pk).first()
        if report is None:
            raise Http404
        path = Path(report.file_path)
        if not report.file_path or not path.exists():
            return Response(
                {"code": "file_missing", "detail": "فایل گزارش در انبار خصوصی یافت نشد."},
                status=status.HTTP_410_GONE,
            )
        report.downloads.create(actor=request.user if request.user.is_authenticated else None)
        return FileResponse(
            open(path, "rb"),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=report.file_name,
        )
