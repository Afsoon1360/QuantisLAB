"""Upload and preview endpoints for raw instrument files.

The preview is intentionally free of any result, QC verdict, factor or confidence
claim: this slice only shows what the file contains (spec v2.1 §6.1).
"""
from __future__ import annotations

import io

from django.db.models import Count
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import UploadedFile
from ..parser.readings import parse_workbook
from ..services.persist import mark_parse_failed, persist_parse_result
from ..services.storage import (
    UploadRejected,
    safe_original_name,
    sha256_bytes,
    store_private_bytes,
    validate_xlsx_bytes,
)

MAX_ISSUES_IN_RESPONSE = 200


def _truthy(value: object) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


class ImportFileUploadView(APIView):
    """POST /api/imports/files — store the raw file and parse its structure."""

    permission_classes = (IsAuthenticated,)
    parser_classes = (MultiPartParser, FormParser)

    def post(self, request):
        upload = request.FILES.get("file")
        if upload is None:
            return Response(
                {"code": "no_file", "detail": "فایلی برای بارگذاری ارسال نشده است."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = upload.read()
        try:
            validate_xlsx_bytes(data)
        except UploadRejected as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_400_BAD_REQUEST,
            )

        digest = sha256_bytes(data)
        previous = UploadedFile.objects.filter(sha256=digest).order_by("id").first()
        if previous is not None and not _truthy(request.data.get("confirm_duplicate")):
            return Response(
                {
                    "code": "duplicate_file",
                    "detail": "این فایل قبلاً با همان اثرانگشت SHA-256 بارگذاری شده است.",
                    "existing_id": previous.id,
                    "existing_uploaded_at": previous.uploaded_at,
                    "hint": "برای ثبت نسخهٔ تکراری، confirm_duplicate=true را صریحاً ارسال کنید.",
                },
                status=status.HTTP_409_CONFLICT,
            )

        stored_path = store_private_bytes(data, digest)
        uploaded_file = UploadedFile.objects.create(
            original_filename=safe_original_name(upload.name or "upload.xlsx"),
            sha256=digest,
            storage_path=stored_path,
            size_bytes=len(data),
            duplicate_of=previous,
            uploaded_by=request.user if request.user.is_authenticated else None,
        )

        try:
            workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        except (KeyError, OSError, TypeError, ValueError, InvalidFileException):
            mark_parse_failed(uploaded_file, "فایل XLSX قابل خواندن نیست.")
            return Response(
                {
                    "id": uploaded_file.id,
                    "parse_status": uploaded_file.parse_status,
                    "code": "parse_failed",
                    "detail": "ساختار فایل قابل خواندن نیست؛ فایل خام برای بررسی نگهداری شد.",
                },
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        try:
            result = parse_workbook(workbook)
        except ValueError as exc:
            mark_parse_failed(uploaded_file, str(exc))
            return Response(
                {
                    "id": uploaded_file.id,
                    "parse_status": uploaded_file.parse_status,
                    "code": "parse_limit_exceeded",
                    "detail": str(exc),
                },
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )
        finally:
            workbook.close()

        persist_parse_result(uploaded_file, result)

        return Response(
            {
                "id": uploaded_file.id,
                "original_filename": uploaded_file.original_filename,
                "sha256": digest,
                "parse_status": uploaded_file.parse_status,
                "parser_version": uploaded_file.parser_version,
                "duplicate_of": previous.id if previous else None,
                "sheets": [
                    {
                        "name": sheet.name,
                        "present": sheet.present,
                        "status": sheet.status,
                        "row_count": sheet.row_count,
                    }
                    for sheet in result.sheets
                ],
                "reading_count": len(result.readings),
                "value_count": len(result.values),
                "issue_count": len(result.issues),
            },
            status=status.HTTP_201_CREATED,
        )


class ImportFilePreviewView(APIView):
    """GET /api/imports/files/{id}/preview — structural preview, no scientific result."""

    permission_classes = (IsAuthenticated,)

    def get(self, request, pk: int):
        uploaded_file = (
            UploadedFile.objects.filter(pk=pk)
            .prefetch_related("readings", "readings__values")
            .first()
        )
        if uploaded_file is None:
            return Response(
                {"code": "not_found", "detail": "فایل یافت نشد."},
                status=status.HTTP_404_NOT_FOUND,
            )

        readings = list(uploaded_file.readings.all()[:500])
        values = [value for reading in readings for value in reading.values.all()]
        state_counts: dict[str, int] = {}
        element_counts: dict[str, int] = {}
        for value in values:
            state_counts[value.value_state] = state_counts.get(value.value_state, 0) + 1
            element_counts[value.element] = element_counts.get(value.element, 0) + 1

        issues = list(uploaded_file.issues.all()[:MAX_ISSUES_IN_RESPONSE])

        return Response(
            {
                "id": uploaded_file.id,
                "original_filename": uploaded_file.original_filename,
                "sha256": uploaded_file.sha256,
                "parse_status": uploaded_file.parse_status,
                "parser_version": uploaded_file.parser_version,
                "notice": "مقدار خام، بدون اعتبار علمی؛ در این مرحله هیچ ارزیابی QC یا ضریبی اعمال نشده است.",
                "reading_count": uploaded_file.readings.count(),
                "value_count": uploaded_file.readings.aggregate(
                    total=Count("values")
                )["total"]
                or 0,
                "value_state_counts": state_counts,
                "element_counts": element_counts,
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
                    for reading in readings
                ],
            }
        )
