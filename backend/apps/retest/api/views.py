"""Retest cycle API (016).

Every route writes through :mod:`apps.retest.services`; no endpoint deletes or
rewrites a reading, so the first value always stays readable.
"""
from __future__ import annotations

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.imports.models import RunReading, Sample
from apps.rules.models import MethodVersion

from .. import services
from ..models import DilutionEvent, RetestCycle, RetestError, RetestReading, RetestRequest
from ..permissions import CanDecideRetest, CanReadRetest, CanRecordRetest
from .serializers import (
    CloseSerializer,
    CycleOpenSerializer,
    DilutionSerializer,
    RetestReadingSerializer,
    RetestRequestSerializer,
    SelectionSerializer,
)

MAX_LIST = 200

ERROR_STATUS = {
    "not_authorized": status.HTTP_403_FORBIDDEN,
    "not_found": status.HTTP_404_NOT_FOUND,
    "cycle_closed": status.HTTP_409_CONFLICT,
    "cycle_reopen_refused": status.HTTP_409_CONFLICT,
    "cycle_sample_locked": status.HTTP_409_CONFLICT,
    "append_only": status.HTTP_409_CONFLICT,
    "selection_locked": status.HTTP_409_CONFLICT,
    "reading_already_selected": status.HTTP_409_CONFLICT,
    "cycle_without_result": status.HTTP_409_CONFLICT,
}


def _error(exc: RetestError) -> Response:
    return Response(
        {"code": exc.code, "detail": exc.message},
        status=ERROR_STATUS.get(exc.code, status.HTTP_400_BAD_REQUEST),
    )


def _not_found(what: str = "چرخه") -> Response:
    return Response(
        {"code": "not_found", "detail": f"{what} یافت نشد."},
        status=status.HTTP_404_NOT_FOUND,
    )


def _validated(serializer_class, data) -> dict:
    serializer = serializer_class(data=data)
    serializer.is_valid(raise_exception=True)
    return dict(serializer.validated_data)


def _decimal(value):
    return None if value is None else str(value)


def _dilution_payload(row: DilutionEvent) -> dict:
    return {
        "id": row.pk,
        "base_reading_id": row.base_reading_id,
        "element": row.element,
        "observed_value": _decimal(row.observed_value),
        "unit": row.unit,
        "dilution_factor": _decimal(row.dilution_factor),
        "reason": row.reason,
        "actor": getattr(row.actor, "username", None),
        "created_at": row.created_at,
        "warnings": list(getattr(row, "warnings", [])),
    }


def _reading_payload(row: RetestReading) -> dict:
    return {
        "id": row.pk,
        "reading_id": row.reading_id,
        "value": _decimal(row.value),
        "unit": row.unit,
        "device_label": row.device_label,
        "method_version_id": row.method_version_id,
        "recorded_by": getattr(row.recorded_by, "username", None),
        "created_at": row.created_at,
    }


def _request_payload(row: RetestRequest) -> dict:
    return {
        "id": row.pk,
        "base_reading_id": row.base_reading_id,
        "element": row.element,
        "reason": row.reason,
        "status": row.status,
        "requested_by": getattr(row.requested_by, "username", None),
        "created_at": row.created_at,
        "readings": [
            _reading_payload(reading) for reading in row.readings.all()[:50]
        ],
    }


def cycle_payload(cycle: RetestCycle) -> dict:
    elements = sorted(
        {row.element for row in cycle.selections.all()}
        | {row.element for row in cycle.dilutions.all()}
    )
    return {
        "id": cycle.pk,
        "sample": {"id": cycle.sample_id, "code": getattr(cycle.sample, "code", "")},
        "method_version_id": cycle.method_version_id,
        "status": cycle.status,
        "reason": cycle.reason,
        "opened_by": getattr(cycle.opened_by, "username", None),
        "opened_at": cycle.opened_at,
        "closed_by": getattr(cycle.closed_by, "username", None),
        "closed_at": cycle.closed_at,
        "close_reason": cycle.close_reason,
        "dilutions": [
            _dilution_payload(row) for row in cycle.dilutions.all()[:50]
        ],
        "requests": [
            _request_payload(row) for row in cycle.requests.all()[:50]
        ],
        "selections": [
            {
                "id": row.pk,
                "element": row.element,
                "selected_reading_id": row.selected_reading_id,
                "superseded_reading_id": row.superseded_reading_id,
                "reason": row.reason,
                "actor": getattr(row.actor, "username", None),
                "created_at": row.created_at,
                "superseded_at": row.superseded_at,
                "is_active": row.is_active,
            }
            for row in cycle.selections.all()[:50]
        ],
        # FR-007: which reading and dilution the reported value comes from.
        "provenance": [services.provenance(cycle, element) for element in elements],
    }


def _cycle(pk: int) -> RetestCycle | None:
    return (
        RetestCycle.objects.select_related("sample", "method_version")
        .filter(pk=pk)
        .first()
    )


def _reading(pk: int) -> RunReading | None:
    return RunReading.objects.filter(pk=pk).first()


class CycleListView(APIView):
    """``GET`` lists cycles; ``POST`` opens (or returns) the open cycle of a sample."""

    def get_permissions(self):
        if self.request.method == "GET":
            return [CanReadRetest()]
        return [CanRecordRetest()]

    def get(self, request):
        queryset = RetestCycle.objects.select_related("sample").all()
        sample_id = request.query_params.get("sample")
        if sample_id:
            queryset = queryset.filter(sample_id=sample_id)
        status_filter = request.query_params.get("status")
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        rows = queryset[:MAX_LIST]
        return Response(
            {"count": len(rows), "cycles": [cycle_payload(row) for row in rows]}
        )

    def post(self, request):
        payload = _validated(CycleOpenSerializer, request.data)
        sample = Sample.objects.filter(pk=payload["sample_id"]).first()
        if sample is None:
            return _not_found("نمونه")
        method = None
        if payload.get("method_version_id"):
            method = MethodVersion.objects.filter(
                pk=payload["method_version_id"]
            ).first()
            if method is None:
                return _not_found("نسخهٔ روش")
        try:
            cycle = services.open_cycle(
                actor=request.user,
                sample=sample,
                method_version=method,
                reason=payload.get("reason", ""),
            )
        except RetestError as exc:
            return _error(exc)
        return Response(
            cycle_payload(_cycle(cycle.pk) or cycle),
            status=status.HTTP_201_CREATED,
        )


class CycleDetailView(APIView):
    permission_classes = (CanReadRetest,)

    def get(self, request, pk: int):
        cycle = _cycle(pk)
        if cycle is None:
            return _not_found()
        return Response(cycle_payload(cycle))


class CycleCloseView(APIView):
    """``POST /api/retest/cycles/<pk>/close`` — closes once, with a reason."""

    permission_classes = (CanRecordRetest,)

    def post(self, request, pk: int):
        cycle = _cycle(pk)
        if cycle is None:
            return _not_found()
        payload = _validated(CloseSerializer, request.data)
        try:
            services.close_cycle(cycle, actor=request.user, reason=payload["reason"])
        except RetestError as exc:
            return _error(exc)
        return Response(cycle_payload(_cycle(pk)))


class DilutionCreateView(APIView):
    permission_classes = (CanRecordRetest,)

    def post(self, request):
        payload = _validated(DilutionSerializer, request.data)
        cycle = _cycle(payload["cycle_id"])
        if cycle is None:
            return _not_found()
        base_reading = _reading(payload["base_reading_id"])
        if base_reading is None:
            return _not_found("قرائت اولیه")
        try:
            event = services.record_dilution(
                actor=request.user,
                cycle=cycle,
                base_reading=base_reading,
                element=payload["element"],
                observed_value=payload["observed_value"],
                unit=payload["unit"],
                dilution_factor=payload["dilution_factor"],
                reason=payload["reason"],
            )
        except RetestError as exc:
            return _error(exc)
        return Response(_dilution_payload(event), status=status.HTTP_201_CREATED)


class RetestRequestCreateView(APIView):
    permission_classes = (CanRecordRetest,)

    def post(self, request):
        payload = _validated(RetestRequestSerializer, request.data)
        cycle = _cycle(payload["cycle_id"])
        if cycle is None:
            return _not_found()
        base_reading = _reading(payload["base_reading_id"])
        if base_reading is None:
            return _not_found("قرائت اولیه")
        try:
            row = services.request_retest(
                actor=request.user,
                cycle=cycle,
                base_reading=base_reading,
                element=payload["element"],
                reason=payload["reason"],
            )
        except RetestError as exc:
            return _error(exc)
        return Response(_request_payload(row), status=status.HTTP_201_CREATED)


class RetestReadingCreateView(APIView):
    permission_classes = (CanRecordRetest,)

    def post(self, request):
        payload = _validated(RetestReadingSerializer, request.data)
        retest_request = RetestRequest.objects.filter(
            pk=payload["request_id"]
        ).first()
        if retest_request is None:
            return _not_found("درخواست تکرار")
        reading = None
        if payload.get("reading_id"):
            reading = _reading(payload["reading_id"])
            if reading is None:
                return _not_found("قرائت تازه")
        method = None
        if payload.get("method_version_id"):
            method = MethodVersion.objects.filter(
                pk=payload["method_version_id"]
            ).first()
            if method is None:
                return _not_found("نسخهٔ روش")
        try:
            row = services.record_retest_reading(
                actor=request.user,
                request=retest_request,
                value=payload.get("value"),
                unit=payload.get("unit", ""),
                device_label=payload.get("device_label", ""),
                method_version=method,
                reading=reading,
            )
        except RetestError as exc:
            return _error(exc)
        return Response(_reading_payload(row), status=status.HTTP_201_CREATED)


class SelectionCreateView(APIView):
    """``POST /api/retest/select`` — the valid reading, with reason and actor."""

    permission_classes = (CanDecideRetest,)

    def post(self, request):
        payload = _validated(SelectionSerializer, request.data)
        cycle = _cycle(payload["cycle_id"])
        if cycle is None:
            return _not_found()
        selected = _reading(payload["selected_reading_id"])
        if selected is None:
            return _not_found("قرائت انتخاب‌شده")
        superseded = None
        if payload.get("superseded_reading_id"):
            superseded = _reading(payload["superseded_reading_id"])
            if superseded is None:
                return _not_found("قرائت جایگزین")
        try:
            services.select_reading(
                actor=request.user,
                cycle=cycle,
                selected_reading=selected,
                element=payload["element"],
                reason=payload["reason"],
                superseded_reading=superseded,
            )
        except RetestError as exc:
            return _error(exc)
        return Response(
            cycle_payload(_cycle(cycle.pk)), status=status.HTTP_201_CREATED
        )


__all__ = [
    "CycleCloseView",
    "CycleDetailView",
    "CycleListView",
    "DilutionCreateView",
    "RetestReadingCreateView",
    "RetestRequestCreateView",
    "SelectionCreateView",
    "cycle_payload",
]
