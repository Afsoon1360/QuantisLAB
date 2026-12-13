"""Limits, number policy and qualifier policy endpoints (015 T003/T009/T016).

Every route is scoped to one method version. A read needs the rules read capability;
a write needs the technical-manager capability and a draft version — the service layer
refuses an approved version, so the API never edits approved data.
"""
from __future__ import annotations

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .. import limits as limit_rules
from ..models import MethodVersion
from ..permissions import CanManageRules, CanReadRules
from ..services import RulesError
from .serializers import (
    MeasurementLimitSerializer,
    NumberPolicySerializer,
    QualifierPolicySerializer,
)
from .views import _error, _not_found, _validated


class _MethodScopedView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [CanReadRules()]
        return [CanManageRules()]

    def _method(self, pk: int) -> MethodVersion | None:
        return MethodVersion.objects.filter(pk=pk).first()


class MethodLimitsView(_MethodScopedView):
    """``GET`` lists the limits of a version; ``POST`` writes one limit (FR-001)."""

    def get(self, request, pk: int):
        method = self._method(pk)
        if method is None:
            return _not_found()
        return Response(limit_rules.limits_payload(method))

    def post(self, request, pk: int):
        method = self._method(pk)
        if method is None:
            return _not_found()
        payload = _validated(MeasurementLimitSerializer, request.data)
        try:
            limit_rules.set_limit(method, actor=request.user, **payload)
        except RulesError as exc:
            return _error(exc)
        return Response(
            limit_rules.limits_payload(method), status=status.HTTP_201_CREATED
        )


class MethodNumberPolicyView(_MethodScopedView):
    """``GET``/``POST`` the significant digits and uncertainty of an element (FR-005)."""

    def get(self, request, pk: int):
        method = self._method(pk)
        if method is None:
            return _not_found()
        return Response(limit_rules.number_policy_payload(method))

    def post(self, request, pk: int):
        method = self._method(pk)
        if method is None:
            return _not_found()
        payload = _validated(NumberPolicySerializer, request.data)
        try:
            limit_rules.set_number_policy(method, actor=request.user, **payload)
        except RulesError as exc:
            return _error(exc)
        return Response(
            limit_rules.number_policy_payload(method), status=status.HTTP_201_CREATED
        )


class MethodQualifierPolicyView(_MethodScopedView):
    """``GET``/``POST`` the ``<``/``>``/negative/zero display policy (FR-003)."""

    def get(self, request, pk: int):
        method = self._method(pk)
        if method is None:
            return _not_found()
        return Response(limit_rules.qualifier_policy_payload(method))

    def post(self, request, pk: int):
        method = self._method(pk)
        if method is None:
            return _not_found()
        payload = _validated(QualifierPolicySerializer, request.data)
        try:
            limit_rules.set_qualifier_policy(method, actor=request.user, **payload)
        except RulesError as exc:
            return _error(exc)
        return Response(
            limit_rules.qualifier_policy_payload(method),
            status=status.HTTP_201_CREATED,
        )


__all__ = [
    "MethodLimitsView",
    "MethodNumberPolicyView",
    "MethodQualifierPolicyView",
]
