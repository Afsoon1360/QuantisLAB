"""Retention report and audit export endpoints (020)."""
from __future__ import annotations

from django.http import HttpResponse
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdmin

from ..services.retention import (
    AuditError,
    build_audit_export,
    retention_report,
)


class RetentionReport(APIView):
    permission_classes = (IsAdmin,)

    def get(self, request):
        as_of = request.query_params.get("as_of")
        data_kind = request.query_params.get("data_kind")
        rows = retention_report(as_of=as_of, data_kind=data_kind)
        items = []
        for row in rows:
            sample = row["sample"]
            items.append(
                {
                    "sample_id": sample.pk,
                    "reception_number": sample.reception_number,
                    "accepted_at": sample.accepted_at,
                    "data_kind": row["data_kind"],
                    "policy_days": row["policy_days"],
                    "personal_fields": row["personal_fields"],
                }
            )
        return Response({"count": len(items), "items": items})


class AuditExport(APIView):
    permission_classes = (IsAdmin,)

    def get(self, request):
        from_date = request.query_params.get("from") or request.query_params.get("from_date")
        to_date = request.query_params.get("to") or request.query_params.get("to_date")
        event_type = request.query_params.get("event_type") or request.query_params.get("type") or ""
        try:
            content, export = build_audit_export(
                actor=request.user,
                from_date=from_date,
                to_date=to_date,
                event_type=event_type,
                filters={"from": from_date, "to": to_date, "event_type": event_type},
            )
        except AuditError as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_409_CONFLICT,
            )
        response = HttpResponse(content, content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{export.file_name}"'
        response["X-Audit-Rows"] = str(export.row_count)
        response["X-Audit-Sha256"] = export.file_sha256
        return response


__all__ = ["AuditExport", "RetentionReport"]