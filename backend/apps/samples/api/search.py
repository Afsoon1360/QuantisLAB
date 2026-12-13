"""Search, sample detail and case view (017 US3).

Counts come from the database aggregate, never from the browser, and an unconfirmed
raw-id mapping is labelled instead of being treated as a laboratory sample.
"""
from __future__ import annotations

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanUseImports

from apps.labconfig.models import TestType

from ..models import Case, Sample
from ..services import tracking
from .requests import event_payload, request_payload
from .serializers import sample_payload

SEARCH_LIMIT = 50


def _sample_payload_with_flags(sample: Sample, *, user, result: dict) -> dict:
    data = sample_payload(sample, user=user)
    data["matched_raw_ids"] = result.get("matched_raw_ids", [])
    data["mapping_status"] = result.get("mapping_status", "approved")
    data["mapping_label"] = (
        "نگاشت تأییدنشده" if data["mapping_status"] == "draft" else "نگاشت تأییدشده"
    )
    return data


class SampleSearch(APIView):
    """``GET /api/samples/samples/search/?q=...`` by acceptance code, raw id or project."""

    permission_classes = (CanUseImports,)

    def get(self, request):
        query = request.query_params.get("q", "")
        results = tracking.search_samples(query, limit=SEARCH_LIMIT)
        return Response(
            {
                "query": query,
                "count": len(results),
                "results": [
                    _sample_payload_with_flags(
                        item["sample"], user=request.user, result=item
                    )
                    for item in results
                ],
            }
        )


class SampleDetail(APIView):
    """``GET /api/samples/samples/<pk>/`` with status trail and test requests."""

    permission_classes = (CanUseImports,)

    def get(self, request, pk: int):
        sample = (
            Sample.objects.select_related("project", "case").filter(pk=pk).first()
        )
        if sample is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        requests = sample.test_requests.select_related("test_type", "method_version")[:200]
        events = sample.status_events.select_related("actor")[:200]
        return Response(
            {
                "sample": sample_payload(sample, user=request.user),
                "requests": [request_payload(row) for row in requests],
                "status_events": [event_payload(row) for row in events],
                "next_statuses": list(
                    tracking.STATUS_FLOW.get(sample.status, ())
                    + tracking.BACKWARD_FLOW.get(sample.status, ())
                ),
                "status_labels": tracking.STATUS_LABELS,
            }
        )


class TestTypeOptions(APIView):
    """``GET /api/samples/test-types/`` — the active test types an operator may choose."""

    permission_classes = (CanUseImports,)

    def get(self, request):
        rows = TestType.objects.filter(is_active=True).order_by("code")[:SEARCH_LIMIT]
        return Response(
            {
                "count": len(rows),
                "test_types": [
                    {"id": row.pk, "code": row.code, "name": row.name} for row in rows
                ],
            }
        )


def _case_payload(case: Case, *, user) -> dict:
    samples = list(
        case.samples.select_related("project", "case").order_by("-accepted_at", "-id")
    )
    return {
        "case": {
            "id": case.pk,
            "code": case.code,
            "title": case.title,
            "project": case.project_id,
            "project_code": case.project.code,
            "project_name": case.project.name,
        },
        "count": len(samples),
        "status_counts": tracking.status_counts(samples),
        "status_labels": tracking.STATUS_LABELS,
        "samples": [sample_payload(row, user=user) for row in samples],
    }


class CaseDetail(APIView):
    """``GET /api/samples/cases/<pk>/`` with every sample and its status."""

    permission_classes = (CanUseImports,)

    def get(self, request, pk: int):
        case = (
            Case.objects.select_related("project").filter(pk=pk).first()
        )
        if case is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(_case_payload(case, user=request.user))


class SampleCase(APIView):
    """``GET /api/samples/samples/<pk>/case/`` builds the simple case when missing (FR-006)."""

    permission_classes = (CanUseImports,)

    def get(self, request, pk: int):
        sample = (
            Sample.objects.select_related("project", "case").filter(pk=pk).first()
        )
        if sample is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        case = tracking.ensure_case(sample=sample, actor=request.user)
        case = Case.objects.select_related("project").get(pk=case.pk)
        return Response(_case_payload(case, user=request.user))


__all__ = [
    "CaseDetail",
    "SampleCase",
    "SampleDetail",
    "SampleSearch",
    "TestTypeOptions",
]
