"""Read-only file list and recorded status transitions (003 T007, T016).

Both describe what happened to a raw file: never a measured result, never a QC verdict.
The status chain is read from append-only :class:`AuditEvent` rows written by
``record_status_change``, so a transition cannot be rewritten or hidden.
"""
from __future__ import annotations

from django.db.models import Count, Exists, OuterRef, Q
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanUseImports

from ..models import AuditEvent, MeasuredValue, RunReading, SampleIdMapping, UploadedFile

FILE_LIST_LIMIT = 200

#: Filters the dashboard cards link to; each one is one server-side queryset.
FILE_FILTERS = ("parse_failed", "unmapped", "no_method")


def _filtered_files(filter_name: str):
    """The files behind one dashboard card; the same definition the summary counts."""
    queryset = UploadedFile.objects.order_by("-uploaded_at", "-id")
    if filter_name == "parse_failed":
        return queryset.filter(parse_status=UploadedFile.ParseStatus.FAILED)
    if filter_name == "no_method":
        return queryset.filter(Q(run__isnull=True) | Q(run__method_version__isnull=True))
    if filter_name == "unmapped":
        approved_mapping = SampleIdMapping.objects.filter(
            source_file_id=OuterRef("source_file_id"),
            raw_text=OuterRef("raw_sample_id"),
            status=SampleIdMapping.Status.APPROVED,
        )
        pending_reading = (
            RunReading.objects.filter(source_file_id=OuterRef("pk"))
            .exclude(raw_sample_id="")
            .annotate(approved=Exists(approved_mapping))
            .filter(approved=False)
        )
        return queryset.annotate(has_unmapped=Exists(pending_reading)).filter(
            has_unmapped=True
        )
    return queryset


def _status_label(value: str) -> str:
    """Human label of a parse status, or the stored value when it is unknown."""
    return dict(UploadedFile.ParseStatus.choices).get(value, value or "—")


def file_list_payload(filter_name: str = "") -> dict:
    """Newest files with structural counts; the payload has no result field by design."""
    applied = filter_name if filter_name in FILE_FILTERS else ""
    files = list(_filtered_files(applied)[:FILE_LIST_LIMIT])
    identifiers = [item.pk for item in files]
    reading_counts = dict(
        UploadedFile.objects.filter(pk__in=identifiers)
        .annotate(total=Count("readings"))
        .values_list("pk", "total")
    )
    value_counts = dict(
        MeasuredValue.objects.filter(reading__source_file__in=identifiers)
        .values("reading__source_file")
        .annotate(total=Count("id"))
        .values_list("reading__source_file", "total")
    )
    issue_counts = dict(
        UploadedFile.objects.filter(pk__in=identifiers)
        .annotate(total=Count("issues"))
        .values_list("pk", "total")
    )

    return {
        "count": len(files),
        "limit": FILE_LIST_LIMIT,
        "filter": applied or None,
        "files": [
            {
                "id": item.id,
                "original_filename": item.original_filename,
                "sha256": item.sha256,
                "parse_status": item.parse_status,
                "parse_status_label": _status_label(item.parse_status),
                "parser_version": item.parser_version,
                "uploaded_at": item.uploaded_at,
                "reading_count": reading_counts.get(item.pk, 0),
                "value_count": value_counts.get(item.pk, 0),
                "issue_count": issue_counts.get(item.pk, 0),
                "sheets": item.sheet_summary,
            }
            for item in files
        ],
    }


class ImportFileStatusHistoryView(APIView):
    """GET /api/imports/files/{id}/status-history — who changed the status, when and why."""

    permission_classes = (CanUseImports,)

    def get(self, request, pk: int):
        uploaded_file = UploadedFile.objects.filter(pk=pk).first()
        if uploaded_file is None:
            return Response(
                {"code": "not_found", "detail": "فایل یافت نشد."},
                status=status.HTTP_404_NOT_FOUND,
            )

        events = AuditEvent.objects.filter(
            source_file=uploaded_file, action=AuditEvent.Action.STATUS_CHANGED
        ).select_related("actor").order_by("created_at", "id")

        return Response(
            {
                "id": uploaded_file.id,
                "original_filename": uploaded_file.original_filename,
                "parse_status": uploaded_file.parse_status,
                "parse_status_label": _status_label(uploaded_file.parse_status),
                "uploaded_at": uploaded_file.uploaded_at,
                "transitions": [
                    {
                        "at": event.created_at,
                        "actor": getattr(event.actor, "username", None),
                        "from_status": event.details.get("from_status", ""),
                        "from_label": _status_label(event.details.get("from_status", "")),
                        "to_status": event.details.get("to_status", ""),
                        "to_label": _status_label(event.details.get("to_status", "")),
                        "reason": event.details.get("reason", ""),
                    }
                    for event in events
                ],
            }
        )
