"""Rules API: versioned catalogues with an audited approval workflow (004).

No endpoint accepts a free formula: only the declared serializer fields are stored.
"""
from __future__ import annotations

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .. import services
from ..models import (
    CorrectionRuleVersion,
    MethodVersion,
    QcRuleVersion,
    ReferenceMaterial,
    RuleApprovalEvent,
)
from ..permissions import CanManageRules, CanReadRules
from .preview import preview_rule
from .serializers import (
    ApprovalSerializer,
    CorrectionRuleDraftSerializer,
    ExecutionModeSerializer,
    MethodDraftSerializer,
    MethodPatchSerializer,
    NoteSerializer,
    PreviewRequestSerializer,
    QcRuleDraftSerializer,
    ReferenceMaterialSerializer,
    ReferenceValueSerializer,
    WavelengthSerializer,
)

MAX_LIST = 200

ERROR_STATUS = {
    "not_technical_manager": status.HTTP_403_FORBIDDEN,
    "not_found": status.HTTP_404_NOT_FOUND,
    "unit_mismatch": status.HTTP_400_BAD_REQUEST,
    "reference_zero": status.HTTP_400_BAD_REQUEST,
    "missing_input": status.HTTP_400_BAD_REQUEST,
    "version_locked": status.HTTP_409_CONFLICT,
    "invalid_transition": status.HTTP_409_CONFLICT,
    "conflicting_rules": status.HTTP_409_CONFLICT,
    "second_eye_rejected": status.HTTP_403_FORBIDDEN,
}


def _error(exc: services.RulesError) -> Response:
    return Response(
        {"code": exc.code, "detail": exc.message},
        status=ERROR_STATUS.get(exc.code, status.HTTP_400_BAD_REQUEST),
    )


def _not_found() -> Response:
    return Response(
        {"code": "not_found", "detail": "نسخه یافت نشد."},
        status=status.HTTP_404_NOT_FOUND,
    )


def _decimal(value):
    return None if value is None else str(value)


def _method_payload(method: MethodVersion) -> dict:
    return {
        "id": method.pk,
        "method_code": method.method_code,
        "method_name": method.method_name,
        "version_number": method.version_number,
        "status": method.status,
        "execution_mode": method.execution_mode,
        "is_hypothetical": method.is_hypothetical,
        "valid_from": method.valid_from,
        "valid_to": method.valid_to,
        "note": method.note,
        "created_by": getattr(method.created_by, "username", None),
        "created_at": method.created_at,
        "approved_by": getattr(method.approved_by, "username", None),
        "approved_at": method.approved_at,
        "retired_at": method.retired_at,
        "source_version_id": method.source_version_id,
        "wavelengths": [
            {
                "element": row.element,
                "base_wavelength_nm": _decimal(row.base_wavelength_nm),
                "unit": row.unit,
                "reason": row.reason,
            }
            for row in method.wavelengths.all()
        ],
    }


def _qc_payload(rule: QcRuleVersion) -> dict:
    return {
        "id": rule.pk,
        "rule_set_code": rule.rule_set_code,
        "version_number": rule.version_number,
        "status": rule.status,
        "qc_type": rule.qc_type,
        "element": rule.element,
        "level_code": rule.level_code,
        "comparison_basis": rule.comparison_basis,
        "unit": rule.unit,
        "lower_limit": _decimal(rule.lower_limit),
        "upper_limit": _decimal(rule.upper_limit),
        "concentration_floor": _decimal(rule.concentration_floor),
        "concentration_floor_limit": _decimal(rule.concentration_floor_limit),
        "method_version_id": rule.method_version_id,
        "is_hypothetical": rule.is_hypothetical,
        "note": rule.note,
        "created_by": getattr(rule.created_by, "username", None),
        "created_at": rule.created_at,
        "approved_by": getattr(rule.approved_by, "username", None),
        "approved_at": rule.approved_at,
    }


def _correction_payload(rule: CorrectionRuleVersion) -> dict:
    return {
        "id": rule.pk,
        "rule_set_code": rule.rule_set_code,
        "version_number": rule.version_number,
        "status": rule.status,
        "correction_type": rule.correction_type,
        "unit": rule.unit,
        "min_observed": _decimal(rule.min_observed),
        "max_factor": _decimal(rule.max_factor),
        "requires_unit_match": rule.requires_unit_match,
        "allow_extrapolation": rule.allow_extrapolation,
        "method_version_id": rule.method_version_id,
        "is_hypothetical": rule.is_hypothetical,
        "note": rule.note,
        "approved_at": rule.approved_at,
    }


def _events(version) -> list[dict]:
    if isinstance(version, MethodVersion):
        rows = version.approval_events.all()
    elif isinstance(version, QcRuleVersion):
        rows = version.approval_events.all()
    else:
        rows = version.approval_events.all()
    return [
        {
            "action": event.action,
            "actor": event.actor_username,
            "note": event.note,
            "created_at": event.created_at,
        }
        for event in rows[:50]
    ]


def _validated(serializer_class, data):
    serializer = serializer_class(data=data)
    serializer.is_valid(raise_exception=True)
    return dict(serializer.validated_data)


class _VersionedListView(APIView):
    model = None
    serializer_class = None
    payload = staticmethod(lambda obj: {})
    create = None

    def get_permissions(self):
        if self.request.method == "GET":
            return [CanReadRules()]
        return [CanManageRules()]

    def get(self, request):
        queryset = self.model.objects.all()[:MAX_LIST]
        return Response(
            {
                "count": len(queryset),
                "versions": [self.payload(row) for row in queryset],
            }
        )


class MethodListView(_VersionedListView):
    model = MethodVersion
    payload = staticmethod(_method_payload)

    def get(self, request):
        queryset = MethodVersion.objects.prefetch_related("wavelengths")[:MAX_LIST]
        code = request.query_params.get("method_code")
        if code:
            queryset = MethodVersion.objects.filter(method_code=code).prefetch_related(
                "wavelengths"
            )[:MAX_LIST]
        return Response(
            {"count": len(queryset), "versions": [_method_payload(row) for row in queryset]}
        )

    def post(self, request):
        payload = _validated(MethodDraftSerializer, request.data)
        try:
            method = services.create_method_draft(
                actor=request.user,
                method_code=payload.pop("method_code"),
                note=payload.pop("note", ""),
                is_hypothetical=payload.pop("is_hypothetical", False),
                **payload,
            )
        except services.RulesError as exc:
            return _error(exc)
        except Exception as exc:  # validation of DB constraints
            return Response(
                {"code": "invalid_method", "detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(_method_payload(method), status=status.HTTP_201_CREATED)


class MethodDetailView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [CanReadRules()]
        return [CanManageRules()]

    def get(self, request, pk: int):
        method = MethodVersion.objects.prefetch_related("wavelengths").filter(pk=pk).first()
        if method is None:
            return _not_found()
        payload = _method_payload(method)
        payload["events"] = _events(method)
        return Response(payload)

    def patch(self, request, pk: int):
        method = MethodVersion.objects.filter(pk=pk).first()
        if method is None:
            return _not_found()
        fields = _validated(MethodPatchSerializer, request.data)
        try:
            fields.pop("method_code", None)
            fields.pop("is_hypothetical", None)
            method = services.update_draft(method, actor=request.user, payload=fields)
        except services.RulesError as exc:
            response = _error(exc)
            if exc.code == "version_locked":
                response.data["hint"] = f"POST /api/rules/methods/{pk}/new-draft"
            return response
        return Response(_method_payload(method))


class MethodActionView(APIView):
    permission_classes = (CanManageRules,)

    def post(self, request, pk: int, action: str):
        method = MethodVersion.objects.filter(pk=pk).first()
        if method is None:
            return _not_found()

        try:
            if action == "approve":
                payload = _validated(ApprovalSerializer, request.data)
                method = services.approve_version(
                    method,
                    request.user,
                    payload.get("note", ""),
                    override_reason=payload.get("override_reason", ""),
                )
            elif action == "reject":
                payload = _validated(NoteSerializer, request.data)
                services.reject_version(method, request.user, payload.get("note", ""))
            elif action == "retire":
                payload = _validated(NoteSerializer, request.data)
                method = services.retire_version(method, request.user, payload.get("note", ""))
            elif action == "new-draft":
                payload = _validated(NoteSerializer, request.data)
                method = services.create_draft_from(
                    method, actor=request.user, note=payload.get("note", "")
                )
            elif action == "execution-mode":
                payload = _validated(ExecutionModeSerializer, request.data)
                method = services.set_execution_mode(
                    method, request.user, payload["mode"], payload.get("note", "")
                )
            elif action == "wavelengths":
                payload = _validated(WavelengthSerializer, request.data)
                services.set_base_wavelength(
                    method,
                    element=payload["element"],
                    wavelength_nm=payload["wavelength_nm"],
                    unit=payload["unit"],
                    actor=request.user,
                    reason=payload.get("reason", ""),
                )
            else:
                return Response(
                    {"code": "unknown_action", "detail": "این عملیات تعریف نشده است."},
                    status=status.HTTP_404_NOT_FOUND,
                )
        except services.RulesError as exc:
            return _error(exc)

        method = MethodVersion.objects.prefetch_related("wavelengths").get(pk=method.pk)
        return Response(_method_payload(method))


class QcRuleListView(_VersionedListView):
    model = QcRuleVersion
    payload = staticmethod(_qc_payload)

    def post(self, request):
        payload = _validated(QcRuleDraftSerializer, request.data)
        try:
            rule = services.create_qc_rule_draft(actor=request.user, payload=payload)
        except services.RulesError as exc:
            return _error(exc)
        except Exception as exc:
            return Response(
                {"code": "invalid_rule", "detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(_qc_payload(rule), status=status.HTTP_201_CREATED)


class QcRuleActionView(APIView):
    permission_classes = (CanManageRules,)

    def post(self, request, pk: int, action: str):
        rule = QcRuleVersion.objects.filter(pk=pk).first()
        if rule is None:
            return _not_found()
        try:
            if action == "approve":
                payload = _validated(ApprovalSerializer, request.data)
                rule = services.approve_version(
                    rule,
                    request.user,
                    payload.get("note", ""),
                    override_reason=payload.get("override_reason", ""),
                )
            elif action == "reject":
                payload = _validated(NoteSerializer, request.data)
                services.reject_version(rule, request.user, payload.get("note", ""))
            elif action == "retire":
                payload = _validated(NoteSerializer, request.data)
                rule = services.retire_version(rule, request.user, payload.get("note", ""))
            elif action == "new-draft":
                payload = _validated(NoteSerializer, request.data)
                rule = services.create_draft_from(
                    rule, actor=request.user, note=payload.get("note", "")
                )
            else:
                return Response(
                    {"code": "unknown_action", "detail": "این عملیات تعریف نشده است."},
                    status=status.HTTP_404_NOT_FOUND,
                )
        except services.RulesError as exc:
            return _error(exc)

        payload = _qc_payload(rule)
        payload["events"] = _events(rule)
        return Response(payload)


class CorrectionListView(_VersionedListView):
    model = CorrectionRuleVersion
    payload = staticmethod(_correction_payload)

    def post(self, request):
        payload = _validated(CorrectionRuleDraftSerializer, request.data)
        try:
            rule = services.create_correction_rule_draft(actor=request.user, payload=payload)
        except services.RulesError as exc:
            return _error(exc)
        except Exception as exc:
            return Response(
                {"code": "invalid_rule", "detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(_correction_payload(rule), status=status.HTTP_201_CREATED)


class CorrectionActionView(APIView):
    permission_classes = (CanManageRules,)

    def post(self, request, pk: int, action: str):
        rule = CorrectionRuleVersion.objects.filter(pk=pk).first()
        if rule is None:
            return _not_found()
        try:
            if action == "approve":
                payload = _validated(ApprovalSerializer, request.data)
                rule = services.approve_version(
                    rule,
                    request.user,
                    payload.get("note", ""),
                    override_reason=payload.get("override_reason", ""),
                )
            elif action == "retire":
                payload = _validated(NoteSerializer, request.data)
                rule = services.retire_version(rule, request.user, payload.get("note", ""))
            elif action == "new-draft":
                payload = _validated(NoteSerializer, request.data)
                rule = services.create_draft_from(
                    rule, actor=request.user, note=payload.get("note", "")
                )
            else:
                return Response(
                    {"code": "unknown_action", "detail": "این عملیات تعریف نشده است."},
                    status=status.HTTP_404_NOT_FOUND,
                )
        except services.RulesError as exc:
            return _error(exc)
        return Response(_correction_payload(rule))


class ReferenceMaterialListView(APIView):
    def get_permissions(self):
        if self.request.method == "GET":
            return [CanReadRules()]
        return [CanManageRules()]

    def get(self, request):
        materials = ReferenceMaterial.objects.prefetch_related("values")[:MAX_LIST]
        return Response(
            {
                "count": len(materials),
                "materials": [
                    {
                        "id": material.pk,
                        "code": material.code,
                        "name": material.name,
                        "kind": material.kind,
                        "batch": material.batch,
                        "certificate_ref": material.certificate_ref,
                        "matrix": material.matrix,
                        "is_certified": material.is_certified,
                        "valid_from": material.valid_from,
                        "valid_to": material.valid_to,
                        "note": material.note,
                        "values": [
                            {
                                "element": row.element,
                                "certified_value": _decimal(row.certified_value),
                                "unit": row.unit,
                                "uncertainty": _decimal(row.uncertainty),
                            }
                            for row in material.values.all()
                        ],
                    }
                    for material in materials
                ],
            }
        )

    def post(self, request):
        try:
            payload = _validated(ReferenceMaterialSerializer, request.data)
            material = services.create_reference_material(
                actor=request.user, code=payload.pop("code"), **payload
            )
        except services.RulesError as exc:
            return _error(exc)
        return Response(
            {
                "id": material.pk,
                "code": material.code,
                "name": material.name,
                "kind": material.kind,
                "batch": material.batch,
                "certificate_ref": material.certificate_ref,
                "matrix": material.matrix,
            },
            status=status.HTTP_201_CREATED,
        )


class ReferenceValueCreateView(APIView):
    permission_classes = (CanManageRules,)

    def post(self, request, pk: int):
        material = ReferenceMaterial.objects.filter(pk=pk).first()
        if material is None:
            return _not_found()
        try:
            payload = _validated(ReferenceValueSerializer, request.data)
            row = services.add_reference_value(material, actor=request.user, **payload)
        except services.RulesError as exc:
            return _error(exc)
        return Response(
            {
                "id": row.pk,
                "material": material.code,
                "element": row.element,
                "certified_value": _decimal(row.certified_value),
                "unit": row.unit,
            },
            status=status.HTTP_201_CREATED,
        )


class RulePreviewView(APIView):
    """POST /api/rules/preview — a numeric preview that writes nothing (012)."""

    permission_classes = (CanReadRules,)

    def post(self, request):
        payload = _validated(PreviewRequestSerializer, request.data)
        rule_id = payload.pop("rule_id")
        rule = QcRuleVersion.objects.filter(pk=rule_id).first()
        if rule is None:
            return _not_found()
        try:
            return Response(preview_rule(rule, payload))
        except services.RulesError as exc:
            return _error(exc)


class RuleEventListView(APIView):
    """GET /api/rules/events — the append-only approval trail."""

    permission_classes = (CanReadRules,)

    def get(self, request):
        events = RuleApprovalEvent.objects.all()[:MAX_LIST]
        return Response(
            {
                "count": len(events),
                "events": [
                    {
                        "action": event.action,
                        "actor": event.actor_username,
                        "note": event.note,
                        "created_at": event.created_at,
                        "method_version_id": event.method_version_id,
                        "qc_rule_version_id": event.qc_rule_version_id,
                        "correction_rule_version_id": event.correction_rule_version_id,
                    }
                    for event in events
                ],
            }
        )
