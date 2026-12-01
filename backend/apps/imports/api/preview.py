"""GET /api/imports/files/{id}/preview — structural preview without a scientific result.

Counting is done by the database over the whole file, and readings are returned page by
page, so a large instrument file never has to be loaded into memory. The response has no
result, QC verdict, factor or confidence field by design (FR-010, FR-014).
"""
from __future__ import annotations

from django.core.paginator import EmptyPage, Paginator
from django.db.models import Count
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import AuditEvent, MeasuredValue, RunReading, UploadedFile
from ..services.audit import record_audit

MAX_ISSUES_IN_RESPONSE = 200
PAGE_SIZE_DEFAULT = 100
PAGE_SIZE_MAX = 500
MAX_ELEMENTS_IN_RESPONSE = 200

NOTICE = (
    "مقدار خام، بدون اعتبار علمی؛ در این مرحله هیچ ارزیابی QC یا ضریبی اعمال نشده است."
)


def _positive_int(value: object, default: int, *, maximum: int | None = None) -> int:
    try:
        parsed = int(str(value))
    except (TypeError, ValueError):
        return default
    if parsed < 1:
        return default
    return min(parsed, maximum) if maximum else parsed


class ImportFilePreviewView(APIView):
    """GET /api/imports/files/{id}/preview — structural preview, no scientific result."""

    permission_classes = (IsAuthenticated,)

    def get(self, request, pk: int):
        uploaded_file = UploadedFile.objects.filter(pk=pk).first()
        if uploaded_file is None:
            return Response(
                {"code": "not_found", "detail": "فایل یافت نشد."},
                status=status.HTTP_404_NOT_FOUND,
            )

        page_number = _positive_int(request.query_params.get("page"), 1)
        page_size = _positive_int(
            request.query_params.get("page_size"),
            PAGE_SIZE_DEFAULT,
            maximum=PAGE_SIZE_MAX,
        )

        values_in_file = MeasuredValue.objects.filter(reading__source_file=uploaded_file)
        state_counts = {
            row["value_state"]: row["total"]
            for row in values_in_file.values("value_state").annotate(total=Count("id"))
        }
        element_counts = {
            row["element"]: row["total"]
            for row in values_in_file.values("element")
            .annotate(total=Count("id"))
            .order_by("-total", "element")[:MAX_ELEMENTS_IN_RESPONSE]
        }
        value_total = sum(state_counts.values())

        paginator = Paginator(
            RunReading.objects.filter(source_file=uploaded_file)
            .order_by("sheet", "row_number")
            .prefetch_related("values"),
            page_size,
        )
        try:
            page = paginator.page(page_number)
        except EmptyPage:
            return Response(
                {
                    "code": "page_out_of_range",
                    "detail": "شمارهٔ صفحهٔ درخواستی خارج از بازهٔ موجود است.",
                    "total_readings": paginator.count,
                    "total_pages": paginator.num_pages,
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        issues = list(uploaded_file.issues.all()[:MAX_ISSUES_IN_RESPONSE])

        record_audit(
            actor=request.user,
            action=AuditEvent.Action.FILE_VIEWED,
            uploaded_file=uploaded_file,
            page=page_number,
            page_size=page_size,
        )

        return Response(
            {
                "id": uploaded_file.id,
                "original_filename": uploaded_file.original_filename,
                "sha256": uploaded_file.sha256,
                "parse_status": uploaded_file.parse_status,
                "parser_version": uploaded_file.parser_version,
                "notice": NOTICE,
                "reading_count": paginator.count,
                "value_count": value_total,
                "value_state_counts": state_counts,
                "element_counts": element_counts,
                "sheets": uploaded_file.sheet_summary,
                "pagination": {
                    "page": page.number,
                    "page_size": page_size,
                    "total_readings": paginator.count,
                    "total_pages": paginator.num_pages,
                    "has_next": page.has_next(),
                    "has_previous": page.has_previous(),
                },
                "issues": [
                    {
                        "severity": issue.severity,
                        "code": issue.code,
                        "sheet": issue.sheet,
                        "cell": issue.cell,
                        "message": issue.message,
                    }
                    for issue in issues
                ],
                "readings": [
                    {
                        "id": reading.id,
                        "sheet": reading.sheet,
                        "row_number": reading.row_number,
                        "raw_sample_id": reading.raw_sample_id,
                        "read_at_text": reading.read_at_text,
                        "kind": reading.kind,
                        "device_fields": reading.device_fields,
                        "values": [
                            {
                                "element": value.element,
                                "wavelength_nm": (
                                    str(value.wavelength_nm) if value.wavelength_nm else None
                                ),
                                "unit": value.unit,
                                "active_header": value.active_header,
                                "raw_text": value.raw_text,
                                "numeric_value": (
                                    str(value.numeric_value)
                                    if value.numeric_value is not None
                                    else None
                                ),
                                "value_state": value.value_state,
                                "source_cell": value.source_cell,
                            }
                            for value in reading.values.all()
                        ],
                    }
                    for reading in page.object_list
                ],
            }
        )
