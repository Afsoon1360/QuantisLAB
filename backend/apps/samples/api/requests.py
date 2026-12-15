"""Test requests and status steps of a sample (017 US1/US2).

Every route writes through :mod:`apps.samples.services.tracking`; a status step is
never a plain field write, so the event row always exists.
"""
from __future__ import annotations

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanApproveVersion, CanUseSamples
from apps.accounts.roles import CAPABILITY_RESULTS_APPROVE, capabilities_for_user
from apps.labconfig.models import TestType
from apps.rules.models import MethodVersion

from ..models import Sample, SampleError
from ..services import tracking
from .serializers import StatusChangeSerializer, TestRequestCreateSerializer, VoidSerializer


def request_payload(row) -> dict:
    return {
        "id": row.pk,
        "test_type": row.test_type_id,
        "test_type_code": row.test_type.code,
        "method_version": row.method_version_id,
        "method_label": (
            f"{row.method_version.method_code} v{row.method_version.version_number}"
            if row.method_version_id
            else None
        ),
        "requested_elements": list(row.requested_elements or []),
        "element_warning": row.element_warning,
        "duplicate_confirmed": row.duplicate_confirmed,
        "status": row.status,
        "status_label": row.get_status_display(),
        "note": row.note,
        "requested_by": getattr(row.requested_by, "username", None),
        "created_at": row.created_at,
    }


def event_payload(row) -> dict:
    return {
        "id": row.pk,
        "from_status": row.from_status,
        "to_status": row.to_status,
        "reason": row.reason,
        "actor": getattr(row.actor, "username", None),
        "created_at": row.created_at,
    }


def _sample_or_none(pk: int) -> Sample | None:
    return Sample.objects.select_related("project", "case").filter(pk=pk).first()


def _error(exc: SampleError) -> Response:
    return Response(
        {"code": exc.code, "detail": exc.message},
        status=status.HTTP_409_CONFLICT,
    )


class TestRequestListCreate(APIView):
    """``GET``/``POST /api/samples/samples/<pk>/requests/``."""

    permission_classes = (CanUseSamples,)

    def get(self, request, pk: int):
        sample = _sample_or_none(pk)
        if sample is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        rows = sample.test_requests.select_related("test_type", "method_version")[:200]
        return Response(
            {
                "sample": sample.pk,
                "count": len(rows),
                "requests": [request_payload(row) for row in rows],
            }
        )

    def post(self, request, pk: int):
        sample = _sample_or_none(pk)
        if sample is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        serializer = TestRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        test_type = TestType.objects.filter(pk=data["test_type"]).first()
        if test_type is None:
            return Response(
                {"code": "test_type_not_found", "detail": "نوع آزمون یافت نشد."},
                status=status.HTTP_404_NOT_FOUND,
            )
        method = None
        if data.get("method_version"):
            method = MethodVersion.objects.filter(pk=data["method_version"]).first()
            if method is None:
                return Response(
                    {"code": "method_not_found", "detail": "نسخهٔ روش یافت نشد."},
                    status=status.HTTP_404_NOT_FOUND,
                )
        try:
            row = tracking.create_test_request(
                actor=request.user,
                sample=sample,
                test_type=test_type,
                method_version=method,
                requested_elements=data.get("requested_elements"),
                note=data.get("note", ""),
                confirm_duplicate=data.get("confirm_duplicate", False),
            )
        except SampleError as exc:
            return _error(exc)
        return Response(request_payload(row), status=status.HTTP_201_CREATED)


class SampleStatusChange(APIView):
    """``POST /api/samples/samples/<pk>/status/`` writes one step and its event."""

    permission_classes = (CanUseSamples,)

    def post(self, request, pk: int):
        sample = _sample_or_none(pk)
        if sample is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        serializer = StatusChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        allow_backward = bool(
            data.get("allow_backward")
            and CAPABILITY_RESULTS_APPROVE in capabilities_for_user(request.user)
        )
        try:
            tracking.transition_status(
                actor=request.user,
                sample=sample,
                to_status=data["status"],
                reason=data.get("reason", ""),
                allow_backward=allow_backward,
            )
        except SampleError as exc:
            return _error(exc)
        return Response(
            {
                "id": sample.pk,
                "status": sample.status,
                "status_label": tracking.STATUS_LABELS.get(sample.status, sample.status),
            }
        )


class SampleVoid(APIView):
    """``POST /api/samples/samples/<pk>/void/`` — the scientific role voids, never deletes."""

    permission_classes = (CanApproveVersion,)

    def post(self, request, pk: int):
        sample = _sample_or_none(pk)
        if sample is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        serializer = VoidSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            tracking.void_sample(
                actor=request.user,
                sample=sample,
                reason=serializer.validated_data["reason"],
            )
        except SampleError as exc:
            return _error(exc)
        return Response(
            {
                "id": sample.pk,
                "status": sample.status,
                "status_label": tracking.STATUS_LABELS.get(sample.status, sample.status),
            }
        )


__all__ = [
    "SampleStatusChange",
    "SampleVoid",
    "TestRequestListCreate",
    "event_payload",
    "request_payload",
]
