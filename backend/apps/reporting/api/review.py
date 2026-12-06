"""Expert review surface over computed results (013).

The read model is built from stored rows only: raw reading, method version, QC
evaluation, correction application, calculation trace and result versions. Nothing
here recalculates a number, so what the reviewer sees is exactly what the engine
wrote. The raw measured text is passed through unchanged (``"<0.01"`` stays text).
"""
from __future__ import annotations

from typing import Any

from django.http import Http404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanApproveVersion, CanUseImports
from apps.engine.corrections import ConversionType
from apps.engine.models import QcEvaluation, ResultValue
from apps.engine.qc_kinds import QcKind
from apps.labconfig.models import InstrumentRun

from ..models import ResultVersion
from ..services import ReviewError, approve_result_version, create_result_version, history
from .serializers import BulkApproveRequest, ResultVersionRequest

RESULT_STATUS_LABELS = {
    ResultValue.Status.OK: "محاسبه‌شده",
    ResultValue.Status.NEEDS_REVIEW: "نیازمند بررسی",
    ResultValue.Status.RETEST_OR_DILUTION_REQUIRED: "نیازمند رقیق‌سازی/قرائت مجدد",
    ResultValue.Status.UNDEFINED: "قانون تعریف‌نشده",
}

EXECUTION_MODE_LABELS = {
    "off": "خاموش",
    "preview": "پیش‌نمایش",
    "approved_auto": "اعمال خودکار مصوب",
}

QC_STATUS_LABELS = {
    QcEvaluation.Status.ACCEPTED: "قبول",
    QcEvaluation.Status.REJECTED: "رد",
    QcEvaluation.Status.UNKNOWN: "نامشخص",
    QcEvaluation.Status.UNDEFINED_RULE: "قانون تعریف‌نشده",
    QcEvaluation.Status.NEEDS_REVIEW: "نیازمند بررسی",
}

VERSION_STATUS_LABELS = {
    ResultVersion.Status.DRAFT: "پیش‌نویس",
    ResultVersion.Status.APPROVED: "تأییدشده",
}

CONVERSION_LABELS = {choice.value: choice.label for choice in ConversionType}
QC_KIND_LABELS = {choice.value: choice.label for choice in QcKind}

#: Plan 016 owns the dilution/retest cycle; this slice only points at it.
RETEST_PLAN = "016-dilution-and-retest-cycle"

PAGE_SIZE_DEFAULT = 50
PAGE_SIZE_MAX = 200


def _dec(value: Any) -> str | None:
    return str(value) if value is not None else None


def _latest_version(result: ResultValue) -> ResultVersion | None:
    return result.versions.order_by("-version_no").first()


def has_open_warning(result: ResultValue) -> bool:
    """True when the row carries an unresolved QC/status warning.

    A drafted change is *not* a warning: it is waiting for approval, which is exactly
    what bulk approval is for. Only the engine verdict and its QC gate are open here.
    """
    if result.status != ResultValue.Status.OK:
        return True
    qc = result.qc_evaluation
    return qc is None or qc.status != QcEvaluation.Status.ACCEPTED


def _qc_payload(result: ResultValue) -> dict:
    qc = result.qc_evaluation
    if qc is None:
        return {"status": None, "label": "بدون ارزیابی QC", "qc_kind": None}
    return {
        "id": qc.pk,
        "status": qc.status,
        "label": QC_STATUS_LABELS.get(qc.status, qc.status),
        "qc_kind": qc.qc_kind,
        "qc_kind_label": QC_KIND_LABELS.get(qc.qc_kind, qc.qc_kind),
        "qc_type": qc.qc_type,
        "rule": qc.rule_id,
        "observed": _dec(qc.observed),
        "reference": _dec(qc.reference),
        "criterion": _dec(qc.criterion),
        "value": _dec(qc.value),
        "unit": qc.unit,
        "note": (qc.detail or {}).get("note", ""),
    }


def _conversion_payload(result: ResultValue) -> list[dict]:
    rows = []
    for application in result.corrections.order_by("id"):
        rule = application.rule
        rows.append(
            {
                "conversion": application.conversion,
                "conversion_label": CONVERSION_LABELS.get(
                    application.conversion, application.conversion
                ),
                "status": application.status,
                "status_label": "اعمال شد"
                if application.status == "applied"
                else "رد شد",
                "rule": rule.pk if rule else None,
                "rule_set_code": rule.rule_set_code if rule else "",
                "rule_version": rule.version_number if rule else None,
                "input_value": _dec(application.input_value),
                "factor": _dec(application.factor),
                "output_value": _dec(application.output_value),
                "reason": application.reason,
            }
        )
    return rows


def _trace_payload(result: ResultValue) -> list[dict]:
    return [
        {
            "step_no": step.step_no,
            "label": step.label,
            "input_value": _dec(step.input_value),
            "output_value": _dec(step.output_value),
            "detail": step.detail,
        }
        for step in result.traces.order_by("step_no")
    ]


def result_row(result: ResultValue) -> dict:
    """One review row; every number comes from a stored engine row."""
    measured = result.measured_value
    reading = result.reading
    method = result.method_version
    version = _latest_version(result)
    open_row = has_open_warning(result)
    pending = version is None or version.status != ResultVersion.Status.APPROVED
    retest = result.status == ResultValue.Status.RETEST_OR_DILUTION_REQUIRED
    return {
        "id": result.pk,
        "sample_id": reading.raw_sample_id,
        "row_kind": reading.kind,
        "element": result.element,
        "wavelength": _dec(measured.wavelength_nm),
        "raw_text": measured.raw_text,
        "value_state": measured.value_state,
        "raw_value": _dec(result.raw_value),
        "proposed_value": _dec(result.proposed_value),
        "official_value": _dec(result.official_value),
        "unit": result.unit,
        "execution_mode": result.execution_mode,
        "execution_mode_label": EXECUTION_MODE_LABELS.get(
            result.execution_mode, result.execution_mode
        ),
        "status": result.status,
        "status_label": RESULT_STATUS_LABELS.get(result.status, result.status),
        "note": result.note,
        "qc": _qc_payload(result),
        "conversions": _conversion_payload(result),
        "trace": _trace_payload(result),
        "review": {
            "version_no": version.version_no if version else None,
            "status": version.status if version else None,
            "status_label": VERSION_STATUS_LABELS.get(version.status, "")
            if version
            else "بدون نسخه",
            "reason": version.reason if version else "",
            "approved_at": version.approved_at.isoformat()
            if version and version.approved_at
            else None,
        },
        "needs_review": open_row,
        "pending_approval": pending,
        "retest": {
            "required": retest,
            "plan": RETEST_PLAN,
            # Plan 016 has not created the cycle yet: no route is invented here.
            "available": False,
        },
        "method": {
            "id": method.pk,
            "method_code": method.method_code,
            "version_number": method.version_number,
            "execution_mode": method.execution_mode,
        },
        "source": {
            "file": result.source_file_id,
            "file_name": result.source_file.original_filename,
            "sha256": result.source_file.sha256,
            "sheet": measured.source_sheet,
            "row": measured.source_row,
            "cell": measured.source_cell,
            "active_header": measured.active_header,
            "unit": measured.unit,
            "wavelength": _dec(measured.wavelength_nm),
        },
    }


def _run(pk: int) -> InstrumentRun:
    run = (
        InstrumentRun.objects.select_related("instrument", "test_type", "method_version")
        .filter(pk=pk)
        .first()
    )
    if run is None:
        raise Http404
    return run


class RunResultsView(APIView):
    """``GET /api/reporting/runs/{id}/results/`` — rows of one instrument session."""

    permission_classes = (CanUseImports,)

    def get(self, request, pk: int):
        run = _run(pk)
        files = run.files.all()
        queryset = (
            ResultValue.objects.filter(source_file__in=files)
            .select_related(
                "measured_value",
                "reading",
                "source_file",
                "method_version",
                "qc_evaluation",
                "qc_evaluation__rule",
            )
            .order_by("reading__sequence_no", "element", "id")
        )

        element = (request.query_params.get("element") or "").strip()
        if element:
            queryset = queryset.filter(element__iexact=element)
        wanted_status = (request.query_params.get("status") or "").strip()
        if wanted_status:
            queryset = queryset.filter(status=wanted_status)
        sample = (request.query_params.get("sample") or "").strip()
        if sample:
            queryset = queryset.filter(reading__raw_sample_id__icontains=sample)

        rows = [result_row(result) for result in queryset]
        total = len(rows)
        open_count = sum(1 for row in rows if row["needs_review"])
        if request.query_params.get("filter") == "needs_review":
            rows = [row for row in rows if row["needs_review"]]

        filtered = len(rows)
        page_size = _page_size(request.query_params.get("page_size"))
        page = _page_number(request.query_params.get("page"))
        start = (page - 1) * page_size
        window = rows[start : start + page_size]
        return Response(
            {
                "run": {
                    "id": run.pk,
                    "instrument": run.instrument_id,
                    "instrument_name": run.instrument.name,
                    "test_type": run.test_type.code,
                    "run_at": run.run_at.isoformat(),
                    "status": run.status,
                    "method_version": run.method_version_id,
                    "file_count": files.count(),
                },
                "count": total,
                "filtered_count": filtered,
                "open_count": open_count,
                "pagination": {
                    "page": page,
                    "page_size": page_size,
                    "total_pages": max(1, (filtered + page_size - 1) // page_size),
                    "has_next": start + page_size < filtered,
                    "has_previous": page > 1,
                },
                "results": window,
            }
        )


def _page_size(raw: str | None) -> int:
    try:
        value = int(raw) if raw else PAGE_SIZE_DEFAULT
    except (TypeError, ValueError):
        return PAGE_SIZE_DEFAULT
    if value < 1:
        return PAGE_SIZE_DEFAULT
    return min(value, PAGE_SIZE_MAX)


def _page_number(raw: str | None) -> int:
    try:
        value = int(raw) if raw else 1
    except (TypeError, ValueError):
        return 1
    return max(1, value)


class ResultChangeView(APIView):
    """``POST /api/reporting/results/{id}/versions/`` — a change with a mandatory reason."""

    permission_classes = (CanApproveVersion,)

    def get(self, request, pk: int):
        result = _result(pk)
        return Response({"result": result.pk, "versions": history(result)})

    def post(self, request, pk: int):
        result = _result(pk)
        serializer = ResultVersionRequest(data=request.data)
        serializer.is_valid(raise_exception=True)
        expected = serializer.validated_data.get("expected_version_no")
        latest = _latest_version(result)
        current = latest.version_no if latest else 0
        if expected is not None and expected != current:
            return Response(
                {
                    "code": "stale_result",
                    "detail": "نتیجه از زمان بازکردن صفحه تغییر کرده است؛ دوباره بارگذاری کنید.",
                    "current_version_no": current,
                },
                status=status.HTTP_409_CONFLICT,
            )
        try:
            version = create_result_version(
                result=result,
                actor=request.user,
                value=serializer.validated_data.get("value"),
                unit=serializer.validated_data.get("unit"),
                reason=serializer.validated_data["reason"],
            )
        except ReviewError as exc:
            return Response(
                {"code": exc.code, "detail": exc.message},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {
                "version_no": version.version_no,
                "status": version.status,
                "status_label": VERSION_STATUS_LABELS.get(version.status, ""),
                "official_value": _dec(version.value),
            },
            status=status.HTTP_201_CREATED,
        )


class BulkApproveView(APIView):
    """Approve several reviewed rows; each row is re-checked on the server."""

    permission_classes = (CanApproveVersion,)

    def post(self, request):
        serializer = BulkApproveRequest(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if not data.get("confirm"):
            return Response(
                {
                    "code": "confirmation_required",
                    "detail": "تأیید گروهی به تأیید صریح نیاز دارد.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        expected = {
            int(key): int(value) for key, value in (data.get("expected") or {}).items()
        }
        approved: list[dict] = []
        skipped: list[dict] = []
        for result_id in data["ids"]:
            result = (
                ResultValue.objects.select_related("qc_evaluation")
                .filter(pk=result_id)
                .first()
            )
            if result is None:
                skipped.append(
                    {"id": result_id, "code": "not_found", "detail": "نتیجه یافت نشد."}
                )
                continue
            version = _latest_version(result)
            if has_open_warning(result):
                skipped.append(
                    {
                        "id": result_id,
                        "code": "open_warning",
                        "detail": "ردیف هشدار باز یا QC غیرقبول دارد؛ تأیید گروهی شامل آن نمی‌شود.",
                    }
                )
                continue
            if version is None:
                skipped.append(
                    {"id": result_id, "code": "no_version", "detail": "نتیجه نسخه‌ای برای تأیید ندارد."}
                )
                continue
            if version.status == ResultVersion.Status.APPROVED:
                skipped.append(
                    {"id": result_id, "code": "already_approved", "detail": "از قبل تأیید شده است."}
                )
                continue
            wanted = expected.get(result_id)
            if wanted is not None and version.version_no != wanted:
                skipped.append(
                    {
                        "id": result_id,
                        "code": "stale_result",
                        "detail": "نسخهٔ نتیجه تغییر کرده است؛ دوباره بارگذاری کنید.",
                    }
                )
                continue
            try:
                approve_result_version(version, request.user)
            except ReviewError as exc:
                skipped.append({"id": result_id, "code": exc.code, "detail": exc.message})
                continue
            approved.append({"id": result_id, "version_no": version.version_no})
        return Response(
            {
                "approved": approved,
                "skipped": skipped,
                "approved_count": len(approved),
                "skipped_count": len(skipped),
            }
        )


def _result(pk: int) -> ResultValue:
    result = ResultValue.objects.filter(pk=pk).first()
    if result is None:
        raise Http404
    return result
