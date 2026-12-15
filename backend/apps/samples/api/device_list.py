"""Instrument list, its template versions and printable labels (018).

The file is built in memory and sent once; the export record keeps its hash, actor and
counts. A general template output always carries the warning inside the file.
"""
from __future__ import annotations

from django.http import HttpResponse
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import (
    CanApproveVersion,
    CanUseDeviceList,
)

from ..export import device_list as service
from ..models import DeviceListExport, DeviceListTemplate, Sample

CSV_TYPE = "text/csv; charset=utf-8"
XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _template_payload(row: DeviceListTemplate) -> dict:
    return {
        "id": row.pk,
        "code": row.code,
        "version_number": row.version_number,
        "columns": list(row.columns),
        "column_labels": [service.FIELD_LABELS.get(name, name) for name in row.columns],
        "status": row.status,
        "status_label": row.get_status_display(),
        "is_general": row.is_general,
        "note": row.note,
        "created_by": getattr(row.created_by, "username", None),
        "created_at": row.created_at,
        "approved_by": getattr(row.approved_by, "username", None),
        "approved_at": row.approved_at,
    }


def _export_payload(row: DeviceListExport) -> dict:
    return {
        "id": row.pk,
        "format": row.export_format,
        "template_version": row.template.version_number if row.template_id else None,
        "row_count": row.row_count,
        "excluded_voided": row.excluded_voided,
        "file_name": row.file_name,
        "file_sha256": row.file_sha256,
        "filters": row.filters,
        "created_by": getattr(row.created_by, "username", None),
        "created_at": row.created_at,
    }


class DeviceListDownload(APIView):
    """``GET /api/samples/samples/device-list/?file_format=csv|xlsx`` — read-only export.

    The query parameter is ``file_format``, not ``format``: DRF reserves ``format`` for
    content negotiation and answers 404 for an unknown value.
    """

    permission_classes = (CanUseDeviceList,)

    def get(self, request):
        export_format = request.query_params.get(
            "file_format", DeviceListExport.Format.CSV
        )
        try:
            result = service.build_device_list(
                actor=request.user,
                export_format=export_format,
                month=request.query_params.get("month", ""),
                status=request.query_params.get("status", ""),
                include_voided=request.query_params.get("include_voided")
                in {"1", "true", "yes"},
            )
        except service.DeviceListError as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_409_CONFLICT,
            )
        response = HttpResponse(
            result.content,
            content_type=XLSX_TYPE if export_format == "xlsx" else CSV_TYPE,
        )
        response["Content-Disposition"] = f'attachment; filename="{result.filename}"'
        # The browser can show the counts and the warning without reading the file.
        response["X-Device-List-Rows"] = str(result.row_count)
        response["X-Device-List-Excluded-Voided"] = str(result.excluded_voided)
        response["X-Device-List-Template"] = (
            f"v{result.template_version}"
            if result.template_version is not None
            else service.GENERAL_CODE
        )
        response["X-Device-List-Warning"] = result.warning
        response["X-Device-List-Sha256"] = result.sha256
        return response


class DeviceListTemplateList(APIView):
    """``GET`` lists versions; ``POST`` creates a draft version (FR-003)."""

    def get_permissions(self):
        if self.request.method == "GET":
            return [CanUseDeviceList()]
        return [CanApproveVersion()]

    def get(self, request):
        rows = list(DeviceListTemplate.objects.order_by("-version_number", "-id")[:50])
        active = service.active_template()
        return Response(
            {
                "count": len(rows),
                "general_columns": list(service.DEFAULT_COLUMNS),
                "general_labels": [
                    service.FIELD_LABELS[name] for name in service.DEFAULT_COLUMNS
                ],
                "allowed_fields": service.FIELD_LABELS,
                "active_template": active.pk if active is not None else None,
                "warning": service.WARNING_TEXT,
                "templates": [_template_payload(row) for row in rows],
            }
        )

    def post(self, request):
        try:
            template = service.create_template_version(
                actor=request.user,
                columns=request.data.get("columns") or [],
                note=str(request.data.get("note", "")),
            )
        except service.DeviceListError as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(_template_payload(template), status=status.HTTP_201_CREATED)


class DeviceListTemplateApprove(APIView):
    permission_classes = (CanApproveVersion,)

    def post(self, request, pk: int):
        template = DeviceListTemplate.objects.filter(pk=pk).first()
        if template is None:
            return Response(
                {"code": "template_not_found", "detail": "نسخهٔ قالب یافت نشد."},
                status=status.HTTP_404_NOT_FOUND,
            )
        try:
            service.approve_template(template=template, actor=request.user)
        except service.DeviceListError as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(_template_payload(template))


class DeviceListExportList(APIView):
    """``GET /api/samples/samples/device-list/exports/`` — who issued what and when."""

    permission_classes = (CanUseDeviceList,)

    def get(self, request):
        rows = list(
            DeviceListExport.objects.select_related("template", "created_by")[:50]
        )
        return Response(
            {"count": len(rows), "exports": [_export_payload(row) for row in rows]}
        )


class SampleLabel(APIView):
    """``GET /api/samples/samples/<pk>/label.svg`` — printable label, QR built locally."""

    permission_classes = (CanUseDeviceList,)

    def get(self, request, pk: int):
        sample = Sample.objects.select_related("project", "case").filter(pk=pk).first()
        if sample is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        svg = service.label_svg(
            sample=sample, include_warning=service.active_template() is None
        )
        response = HttpResponse(svg, content_type="image/svg+xml; charset=utf-8")
        # Inline so the preview iframe can show it without a second download.
        response["Content-Disposition"] = (
            f'inline; filename="label-{sample.reception_number}.svg"'
        )
        return response


__all__ = [
    "DeviceListDownload",
    "DeviceListExportList",
    "DeviceListTemplateApprove",
    "DeviceListTemplateList",
    "SampleLabel",
]
