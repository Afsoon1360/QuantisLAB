"""POST /api/imports/files — store the raw instrument file and parse its structure.

The raw bytes are validated before anything is written (type, size, archive shape),
identified by SHA-256, and stored outside the static/media-for-browsers tree. Nothing
here evaluates QC, corrects a value or interprets an instrument code.
"""
from __future__ import annotations

import io

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanUseImports
from apps.labconfig.models import Instrument

from ..models import AuditEvent, UploadedFile
from ..parser.profiles import ParserProfileError, get_profile
from .files import file_list_payload
from ..services.audit import record_audit
from ..services.persist import mark_parse_failed, persist_parse_result
from ..services.state import record_status_change
from ..services.storage import (
    UploadRejected,
    check_declared_size,
    safe_original_name,
    sha256_bytes,
    store_private_bytes,
    validate_xlsx_bytes,
)

UPLOADED = UploadedFile.ParseStatus.UPLOADED
PARSED = UploadedFile.ParseStatus.PARSED
FAILED = UploadedFile.ParseStatus.FAILED


def _truthy(value: object) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


class ImportFileUploadView(APIView):
    """GET /api/imports/files — newest files; POST /api/imports/files — upload and parse."""

    permission_classes = (CanUseImports,)
    parser_classes = (MultiPartParser, FormParser)

    def get(self, request):
        """Structural file list; one URL serves the list and the upload by method."""
        return Response(file_list_payload(request.query_params.get("filter", "")))

    def post(self, request):
        upload = request.FILES.get("file")
        if upload is None:
            return Response(
                {"code": "no_file", "detail": "فایلی برای بارگذاری ارسال نشده است."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 023 FR-001: a device without a tested importer never accepts an upload.
        instrument_id = request.data.get("instrument")
        if instrument_id:
            instrument = Instrument.objects.filter(pk=instrument_id).first()
            if instrument is None:
                return Response(
                    {"code": "instrument_not_found", "detail": "دستگاه یافت نشد."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if not instrument.ready_for_import:
                return Response(
                    {
                        "code": "instrument_not_ready",
                        "detail": "برای این دستگاه واردکنندهٔ آزموده ثبت نشده است؛ "
                        "آپلود مسدود شد و هیچ فایلی ذخیره نشد.",
                    },
                    status=status.HTTP_409_CONFLICT,
                )

        try:
            profile = get_profile(
                request.data.get("parser_profile") or request.data.get("profile")
            )
        except ParserProfileError as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_409_CONFLICT,
            )

        try:
            # Reject an oversized body from its declared size before reading it.
            check_declared_size(getattr(upload, "size", None))
        except UploadRejected as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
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
            parser_profile=profile.name,
            parser_version=profile.version,
            duplicate_of=previous,
            uploaded_by=request.user if request.user.is_authenticated else None,
        )
        record_status_change(
            uploaded_file,
            from_status="",
            to_status=UPLOADED,
            actor=request.user,
            reason="file_uploaded",
        )

        try:
            workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        except (KeyError, OSError, TypeError, ValueError, InvalidFileException):
            mark_parse_failed(uploaded_file, "فایل XLSX قابل خواندن نیست.")
            record_status_change(
                uploaded_file,
                from_status=UPLOADED,
                to_status=FAILED,
                actor=request.user,
                reason="workbook_not_readable",
            )
            record_audit(
                actor=request.user,
                action=AuditEvent.Action.FILE_UPLOADED,
                uploaded_file=uploaded_file,
                outcome="parse_failed",
            )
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
            result = profile.parse(workbook)
        except ValueError as exc:
            mark_parse_failed(uploaded_file, str(exc))
            record_status_change(
                uploaded_file,
                from_status=UPLOADED,
                to_status=FAILED,
                actor=request.user,
                reason="parse_limit_exceeded",
            )
            record_audit(
                actor=request.user,
                action=AuditEvent.Action.FILE_UPLOADED,
                uploaded_file=uploaded_file,
                outcome="parse_limit_exceeded",
            )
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
        record_status_change(
            uploaded_file,
            from_status=UPLOADED,
            to_status=uploaded_file.parse_status,
            actor=request.user,
            reason="structure_parsed",
            duplicate_of=previous.id if previous else None,
        )
        record_audit(
            actor=request.user,
            action=AuditEvent.Action.FILE_UPLOADED,
            uploaded_file=uploaded_file,
            outcome="parsed",
            duplicate_of=previous.id if previous else None,
        )

        return Response(
            {
                "id": uploaded_file.id,
                "original_filename": uploaded_file.original_filename,
                "sha256": digest,
                "parse_status": uploaded_file.parse_status,
                "parser_version": uploaded_file.parser_version,
                "parser_profile": uploaded_file.parser_profile,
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
