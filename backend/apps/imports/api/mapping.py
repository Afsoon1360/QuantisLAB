"""Identifier listing, mapping and row-kind endpoints (002).

Every response states whether the file is ready for QC evaluation. Nothing here guesses
a sample: a mapping exists only because a person created and approved it.
"""
from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import RunReading, Sample, SampleIdMapping, UploadedFile
from ..services.id_mapping import (
    MappingError,
    approve_mapping,
    get_or_create_mapping,
    identifiers_for_file,
    is_ready_for_qc,
    unmapped_identifiers,
)
from ..services.row_kind import RowKindError, set_row_kind

NOT_FOUND = {"code": "not_found", "detail": "فایل یافت نشد."}


def _file(pk: int) -> UploadedFile | None:
    return UploadedFile.objects.filter(pk=pk).first()


def _mapping_payload(mapping: SampleIdMapping) -> dict:
    return {
        "id": mapping.id,
        "raw_text": mapping.raw_text,
        "sample_code": mapping.sample.code,
        "status": mapping.status,
        "reason": mapping.reason,
        "approved_at": mapping.approved_at,
    }


class FileIdentifiersView(APIView):
    """GET /api/imports/files/{id}/identifiers — raw ids with counts and mapping state."""

    permission_classes = (IsAuthenticated,)

    def get(self, request, pk: int):
        uploaded_file = _file(pk)
        if uploaded_file is None:
            return Response(NOT_FOUND, status=status.HTTP_404_NOT_FOUND)

        identifiers = identifiers_for_file(uploaded_file)
        unmapped = unmapped_identifiers(uploaded_file)

        return Response(
            {
                "id": uploaded_file.id,
                "parse_status": uploaded_file.parse_status,
                "ready_for_qc": is_ready_for_qc(uploaded_file),
                "identifier_count": len(identifiers),
                "unmapped_count": len(unmapped),
                "unmapped": unmapped,
                "identifiers": identifiers,
            }
        )


class FileMappingCreateView(APIView):
    """POST /api/imports/files/{id}/mappings — create or re-point a draft mapping."""

    permission_classes = (IsAuthenticated,)

    def post(self, request, pk: int):
        uploaded_file = _file(pk)
        if uploaded_file is None:
            return Response(NOT_FOUND, status=status.HTTP_404_NOT_FOUND)

        raw_text = str(request.data.get("raw_text", "")).strip()
        sample_code = str(request.data.get("sample_code", "")).strip()
        reason = str(request.data.get("reason", "")).strip()

        sample = Sample.objects.filter(code=sample_code).first()
        if sample is None:
            return Response(
                {
                    "code": "sample_not_found",
                    "detail": "نمونهٔ آزمایشگاهی با این شناسه ثبت نشده است؛ ابتدا نمونه را ثبت کنید.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            mapping = get_or_create_mapping(
                uploaded_file,
                raw_text=raw_text,
                sample=sample,
                actor=request.user,
                reason=reason,
            )
        except MappingError as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "mapping": _mapping_payload(mapping),
                "parse_status": uploaded_file.parse_status,
                "ready_for_qc": is_ready_for_qc(uploaded_file),
            },
            status=status.HTTP_201_CREATED,
        )


class FileMappingApproveView(APIView):
    """POST /api/imports/files/{id}/mappings/{mapping_id}/approve — approve a draft."""

    permission_classes = (IsAuthenticated,)

    def post(self, request, pk: int, mapping_id: int):
        uploaded_file = _file(pk)
        if uploaded_file is None:
            return Response(NOT_FOUND, status=status.HTTP_404_NOT_FOUND)

        mapping = SampleIdMapping.objects.filter(
            pk=mapping_id, source_file=uploaded_file
        ).select_related("sample", "source_file").first()
        if mapping is None:
            return Response(
                {"code": "mapping_not_found", "detail": "نگاشت یافت نشد."},
                status=status.HTTP_404_NOT_FOUND,
            )

        approve_mapping(
            mapping,
            actor=request.user,
            reason=str(request.data.get("reason", "")).strip(),
        )

        return Response(
            {
                "mapping": _mapping_payload(mapping),
                "parse_status": uploaded_file.parse_status,
                "ready_for_qc": is_ready_for_qc(uploaded_file),
            }
        )


class ReadingKindView(APIView):
    """PATCH /api/imports/files/{id}/readings/{reading_id}/kind — set a row kind."""

    permission_classes = (IsAuthenticated,)

    def patch(self, request, pk: int, reading_id: int):
        uploaded_file = _file(pk)
        if uploaded_file is None:
            return Response(NOT_FOUND, status=status.HTTP_404_NOT_FOUND)

        reading = RunReading.objects.filter(pk=reading_id, source_file=uploaded_file).first()
        if reading is None:
            return Response(
                {"code": "reading_not_found", "detail": "ردیف قرائت یافت نشد."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            set_row_kind(
                reading,
                str(request.data.get("kind", "")).strip(),
                actor=request.user,
                reason=str(request.data.get("reason", "")).strip(),
            )
        except RowKindError as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "reading_id": reading.id,
                "raw_sample_id": reading.raw_sample_id,
                "kind": reading.kind,
            }
        )
