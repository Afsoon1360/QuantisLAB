"""First dashboard over stored rows (014).

Every number is a database count and every card names the exact list it links to, so
the summary can never disagree with the list behind it. Nothing here computes a
scientific value or draws a point that was not recorded by the engine: an element
without QC rows gets an empty chart, not a line at zero.
"""
from __future__ import annotations

from typing import Any

from django.db.models import Exists, OuterRef, Q, QuerySet
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanUseImports
from apps.engine.models import QcEvaluation, ResultValue
from apps.engine.qc_kinds import QcKind
from apps.imports.models import RunReading, SampleIdMapping, UploadedFile

from .review import QC_STATUS_LABELS, RESULT_STATUS_LABELS

QC_KIND_LABELS = {choice.value: choice.label for choice in QcKind}

#: Longest list a dashboard queue or a QC table returns; the payload says if it was cut.
QUEUE_LIMIT = 20
QC_LIST_LIMIT = 200


def _dec(value: Any) -> str | None:
    return str(value) if value is not None else None


def files_without_method() -> QuerySet[UploadedFile]:
    """Files that cannot be processed yet because no approved method is attached."""
    return UploadedFile.objects.filter(
        Q(run__isnull=True) | Q(run__method_version__isnull=True)
    )


def files_with_unmapped_ids() -> QuerySet[UploadedFile]:
    """Files holding at least one raw identifier without an approved mapping.

    The card counts files, not raw codes, so the number always equals the filtered
    file list it opens. Conflicted mappings are listed on the file page itself.
    """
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
    return UploadedFile.objects.annotate(has_unmapped=Exists(pending_reading)).filter(
        has_unmapped=True
    )


def results_needing_review() -> QuerySet[ResultValue]:
    """Rows whose engine verdict or QC gate is still open (same rule as 013)."""
    return ResultValue.objects.exclude(
        status=ResultValue.Status.OK,
        qc_evaluation__status=QcEvaluation.Status.ACCEPTED,
    )


def _file_item(uploaded: UploadedFile) -> dict:
    return {
        "id": uploaded.pk,
        "title": uploaded.original_filename,
        "subtitle": dict(UploadedFile.ParseStatus.choices).get(
            uploaded.parse_status, uploaded.parse_status
        ),
        "meta": f"#{uploaded.pk} — {uploaded.uploaded_at:%Y-%m-%d %H:%M}",
        "href": f"/imports/{uploaded.pk}",
    }


def _result_item(result: ResultValue) -> dict:
    qc = result.qc_evaluation
    return {
        "id": result.pk,
        "title": f"{result.element} = {result.official_value if result.official_value is not None else '—'}",
        "subtitle": RESULT_STATUS_LABELS.get(result.status, result.status),
        "meta": f"{result.reading.raw_sample_id or '—'} — "
        f"{QC_STATUS_LABELS.get(qc.status, 'بدون ارزیابی QC') if qc else 'بدون ارزیابی QC'}",
        "href": "/review?filter=needs_review",
    }


def pending_queues() -> list[dict]:
    """The three action queues; each count is the same queryset the items come from."""
    files_without = files_without_method().order_by("-uploaded_at", "-id")
    unmapped = files_with_unmapped_ids().order_by("-uploaded_at", "-id")
    results = results_needing_review().select_related(
        "reading", "qc_evaluation"
    ).order_by("-id")

    queues = []
    for key, label, href, queryset, builder in (
        (
            "files_without_method",
            "فایل بدون روش مصوب",
            "/imports?filter=no_method",
            files_without,
            _file_item,
        ),
        (
            "unapproved_mappings",
            "نگاشت تأییدنشده",
            "/imports?filter=unmapped",
            unmapped,
            _file_item,
        ),
        (
            "results_needing_review",
            "نتیجهٔ نیازمند بررسی",
            "/review?filter=needs_review",
            results,
            _result_item,
        ),
    ):
        total = queryset.count()
        rows = list(queryset[:QUEUE_LIMIT])
        queues.append(
            {
                "key": key,
                "label": label,
                "href": href,
                "count": total,
                "truncated": total > len(rows),
                "items": [builder(row) for row in rows],
            }
        )
    return queues


def summary_payload() -> dict:
    """Cards plus the queue counts, all from stored rows (FR-001, FR-008)."""
    parse_errors = UploadedFile.objects.filter(
        parse_status=UploadedFile.ParseStatus.FAILED
    ).count()
    unmapped = files_with_unmapped_ids().count()
    accepted = QcEvaluation.objects.filter(status=QcEvaluation.Status.ACCEPTED).count()
    rejected = QcEvaluation.objects.filter(status=QcEvaluation.Status.REJECTED).count()
    pending = results_needing_review().count()
    without_method = files_without_method().count()
    files = UploadedFile.objects.count()

    cards = [
        {
            "key": "files",
            "label": "فایل‌های واردشده",
            "value": files,
            "unit": "فایل",
            "href": "/imports",
            "note": "همهٔ فایل‌های ثبت‌شده",
        },
        {
            "key": "parse_errors",
            "label": "خطای پارس",
            "value": parse_errors,
            "unit": "فایل",
            "href": "/imports?filter=parse_failed",
            "note": "فایل‌هایی که خواندن ساختاری‌شان ناموفق بود",
        },
        {
            "key": "unmapped_codes",
            "label": "کدهای بی‌تطبیق",
            "value": unmapped,
            "unit": "فایل",
            "href": "/imports?filter=unmapped",
            "note": "فایل‌های دارای دست‌کم یک کد بدون نگاشت تأییدشده",
        },
        {
            "key": "qc_accepted",
            "label": "QC قبول",
            "value": accepted,
            "unit": "ارزیابی",
            "href": "/qc?status=accepted",
            "note": "ارزیابی‌های ثبت‌شده با حکم قبول",
        },
        {
            "key": "qc_rejected",
            "label": "QC رد",
            "value": rejected,
            "unit": "ارزیابی",
            "href": "/qc?status=rejected",
            "note": "ارزیابی‌های ثبت‌شده با حکم رد",
        },
        {
            "key": "pending_review",
            "label": "موارد منتظر بررسی",
            "value": pending,
            "unit": "نتیجه",
            "href": "#pending-queue",
            "note": "نتیجه‌های با وضعیت باز یا QC غیرقبول",
        },
    ]

    return {
        "generated_at": timezone.now().isoformat(),
        "cards": cards,
        "counts": {
            "files": files,
            "parse_errors": parse_errors,
            "unmapped_files": unmapped,
            "qc_accepted": accepted,
            "qc_rejected": rejected,
            "results_needing_review": pending,
            "files_without_method": without_method,
        },
        "pending": {
            "files_without_method": without_method,
            "unapproved_mappings": unmapped,
            "results_needing_review": pending,
        },
    }


class DashboardSummaryView(APIView):
    """``GET /api/dashboard/summary/`` — cards, counts and queue totals."""

    permission_classes = (CanUseImports,)

    def get(self, request):
        return Response(summary_payload())


class DashboardPendingView(APIView):
    """``GET /api/dashboard/pending/`` — the action queue behind the cards."""

    permission_classes = (CanUseImports,)

    def get(self, request):
        queues = pending_queues()
        return Response(
            {
                "generated_at": timezone.now().isoformat(),
                "queues": queues,
                "counts": {queue["key"]: queue["count"] for queue in queues},
            }
        )


def _qc_point(row: QcEvaluation) -> dict:
    return {
        "id": row.pk,
        "element": row.element,
        "qc_kind": row.qc_kind,
        "qc_kind_label": QC_KIND_LABELS.get(row.qc_kind, row.qc_kind),
        "status": row.status,
        "status_label": QC_STATUS_LABELS.get(row.status, row.status),
        "observed": _dec(row.observed),
        "reference": _dec(row.reference),
        "criterion": _dec(row.criterion),
        "value": _dec(row.value),
        "unit": row.unit,
        "file": row.source_file_id,
        "created_at": row.created_at.isoformat(),
    }


class QcTrendView(APIView):
    """``GET /api/dashboard/qc-trend/?element=Cu`` — recorded QC points only."""

    permission_classes = (CanUseImports,)

    def get(self, request):
        elements = sorted(
            QcEvaluation.objects.order_by()
            .values_list("element", flat=True)
            .distinct()
        )
        element = (request.query_params.get("element") or "").strip()
        points = []
        if element:
            rows = QcEvaluation.objects.filter(element__iexact=element).order_by(
                "created_at", "id"
            )[:500]
            points = [_qc_point(row) for row in rows]
        return Response(
            {
                "element": element or None,
                "elements": elements,
                "count": len(points),
                "points": points,
            }
        )


class QcEvaluationListView(APIView):
    """``GET /api/dashboard/qc-evaluations/`` — the list behind the QC cards."""

    permission_classes = (CanUseImports,)

    def get(self, request):
        queryset = QcEvaluation.objects.select_related("source_file").order_by(
            "-created_at", "-id"
        )
        status = (request.query_params.get("status") or "").strip()
        if status:
            queryset = queryset.filter(status=status)
        element = (request.query_params.get("element") or "").strip()
        if element:
            queryset = queryset.filter(element__iexact=element)
        total = queryset.count()
        rows = list(queryset[:QC_LIST_LIMIT])
        return Response(
            {
                "count": total,
                "limit": QC_LIST_LIMIT,
                "truncated": total > len(rows),
                "evaluations": [
                    {**_qc_point(row), "file_name": row.source_file.original_filename}
                    for row in rows
                ],
            }
        )
