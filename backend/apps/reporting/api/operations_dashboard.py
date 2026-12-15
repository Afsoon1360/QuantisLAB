"""The five remaining management dashboards of spec §10 (026).

Every number is a database count over stored rows; nothing is computed in the browser
and no missing value is replaced by an invented number. When no row supports a metric
the card shows zero, an empty list, or ``null`` (shown as «نامشخص»).
"""
from __future__ import annotations

from datetime import datetime, time

import jdatetime
from django.db.models import Count
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanUseImports
from apps.engine.models import QcEvaluation
from apps.imports.models import (
    MeasuredValue,
    RunReading,
    SampleIdMapping,
    UploadedFile,
)
from apps.labconfig.models import Instrument
from apps.reporting.models import (
    ReportDownloadEvent,
    ReportVersion,
    ResultVersion,
)
from apps.retest.models import RetestCycle
from apps.samples.models import Sample as ReceptionSample
from apps.samples.models import TestRequest
from apps.samples.services.calendar import jalali_date, jalali_month

from .dashboard import (
    files_with_unmapped_ids,
    files_without_method,
    results_needing_review,
)


def _card(key: str, label: str, value, unit: str, href: str, note: str = "") -> dict:
    return {
        "key": key,
        "label": label,
        "value": value,
        "unit": unit,
        "href": href,
        "note": note,
    }


def _item(title: str, subtitle: str, meta: str, href: str) -> dict:
    return {"title": title, "subtitle": subtitle, "meta": meta, "href": href}


def _jalali_month_start(now) -> datetime:
    day = jalali_date(now)
    gregorian = jdatetime.date(day.year, day.month, 1).togregorian()
    naive = datetime.combine(gregorian, time.min)
    return timezone.make_aware(naive, timezone.get_current_timezone())


def reception_payload(now=None) -> dict:
    now = now or timezone.now()
    year, month = jalali_month(now)
    month_rows = ReceptionSample.objects.filter(jalali_year=year, jalali_month=month)
    today = ReceptionSample.objects.filter(accepted_at__date=timezone.localdate(now))
    waiting = ReceptionSample.objects.filter(
        status__in=[ReceptionSample.Status.ACCEPTED, ReceptionSample.Status.QUEUED]
    )
    internal = month_rows.filter(origin=ReceptionSample.Origin.INTERNAL).count()
    external = month_rows.filter(origin=ReceptionSample.Origin.EXTERNAL).count()
    recent = ReceptionSample.objects.select_related("project").order_by(
        "-accepted_at", "-id"
    )[:10]
    cards = [
        _card("today", "پذیرش امروز", today.count(), "نمونه", "/samples"),
        _card("month", "پذیرش ماه جاری", month_rows.count(), "نمونه", "/samples"),
        _card("waiting", "در انتظار آزمایش", waiting.count(), "نمونه", "/samples"),
        _card(
            "internal",
            "سهم داخلی ماه",
            internal,
            "نمونه",
            "/samples?origin=internal",
        ),
        _card(
            "external",
            "سهم خارجی ماه",
            external,
            "نمونه",
            "/samples?origin=external",
        ),
    ]
    items = [
        _item(
            row.reception_number,
            row.get_origin_display(),
            f"{row.project.code} — {row.get_status_display()}",
            f"/samples/{row.pk}",
        )
        for row in recent
    ]
    return {
        "generated_at": now.isoformat(),
        "cards": cards,
        "items": items,
        "counts": {
            "today": today.count(),
            "month": month_rows.count(),
            "waiting": waiting.count(),
            "internal": internal,
            "external": external,
        },
    }


def _average_days_to_report() -> str | None:
    """Mean days from reception to a published report, only for linked pairs.

    A sample and a report are linked only through an approved raw-id mapping whose
    laboratory code equals the accepted reception number. Without a pair no average
    exists and ``None`` is returned instead of a made-up number.
    """
    durations: list[float] = []
    reports = ReportVersion.objects.filter(
        status=ReportVersion.Status.PUBLISHED
    ).select_related("result_set")
    for report in reports:
        codes = SampleIdMapping.objects.filter(
            source_file_id=report.result_set.source_file_id,
            status=SampleIdMapping.Status.APPROVED,
        ).values_list("sample__code", flat=True)
        sample = (
            ReceptionSample.objects.filter(reception_number__in=list(codes))
            .order_by("accepted_at")
            .first()
        )
        if sample is None:
            continue
        days = (report.created_at - sample.accepted_at).total_seconds() / 86400
        if days >= 0:
            durations.append(days)
    if not durations:
        return None
    return f"{sum(durations) / len(durations):.1f}"


def management_payload(now=None) -> dict:
    now = now or timezone.now()
    year, month = jalali_month(now)
    month_start = _jalali_month_start(now)
    month_samples = ReceptionSample.objects.filter(jalali_year=year, jalali_month=month)
    month_reports = ReportVersion.objects.filter(
        status=ReportVersion.Status.PUBLISHED, created_at__gte=month_start
    )
    open_samples = ReceptionSample.objects.exclude(
        status__in=[ReceptionSample.Status.REPORTED, ReceptionSample.Status.VOIDED]
    )
    pending_requests = TestRequest.objects.filter(status=TestRequest.Status.PENDING)
    average_days = _average_days_to_report()
    internal = ReceptionSample.objects.filter(origin=ReceptionSample.Origin.INTERNAL).count()
    external = ReceptionSample.objects.filter(origin=ReceptionSample.Origin.EXTERNAL).count()
    cards = [
        _card("month_in", "پذیرش ماه جاری", month_samples.count(), "نمونه", "/samples"),
        _card("month_out", "گزارش منتشرشدهٔ ماه", month_reports.count(), "گزارش", "/reports"),
        _card("open_work", "کارهای باز", open_samples.count(), "نمونه", "/samples"),
        _card(
            "pending_requests",
            "درخواست آزمون در انتظار",
            pending_requests.count(),
            "درخواست",
            "/samples",
        ),
        _card(
            "avg_days_to_report",
            "میانگین روز از پذیرش تا گزارش",
            average_days if average_days is not None else "نامشخص",
            "روز",
            "/reports",
            "فقط برای نمونه‌های متصل با نگاشت تأییدشده",
        ),
        _card("internal_total", "سهم داخلی", internal, "نمونه", "/samples?origin=internal"),
        _card("external_total", "سهم خارجی", external, "نمونه", "/samples?origin=external"),
    ]
    items = [
        _item(
            row.reception_number,
            row.get_status_display(),
            f"{row.project.code} — {row.accepted_at:%Y-%m-%d}",
            f"/samples/{row.pk}",
        )
        for row in open_samples.select_related("project").order_by("-accepted_at", "-id")[:10]
    ]
    return {
        "generated_at": now.isoformat(),
        "cards": cards,
        "items": items,
        "counts": {
            "month_in": month_samples.count(),
            "month_out": month_reports.count(),
            "open_work": open_samples.count(),
            "pending_requests": pending_requests.count(),
            "avg_days_to_report": average_days,
            "internal": internal,
            "external": external,
        },
    }


def instruments_payload(now=None) -> dict:
    now = now or timezone.now()
    items = []
    total_runs = total_files = 0
    for instrument in Instrument.objects.order_by("name", "model"):
        runs = instrument.runs.count()
        files = UploadedFile.objects.filter(run__instrument=instrument).count()
        readings = RunReading.objects.filter(source_file__run__instrument=instrument).count()
        accepted = QcEvaluation.objects.filter(
            source_file__run__instrument=instrument,
            status=QcEvaluation.Status.ACCEPTED,
        ).count()
        rejected = QcEvaluation.objects.filter(
            source_file__run__instrument=instrument,
            status=QcEvaluation.Status.REJECTED,
        ).count()
        total_runs += runs
        total_files += files
        items.append(
            _item(
                f"{instrument.name} ({instrument.model})",
                f"نوبت: {runs} · فایل: {files} · قرائت: {readings}",
                f"QC قبول: {accepted} · QC رد: {rejected}",
                "/imports",
            )
        )
    open_retests = RetestCycle.objects.filter(status=RetestCycle.Status.OPEN).count()
    cards = [
        _card("instruments", "دستگاه‌ها", Instrument.objects.count(), "دستگاه", "/imports"),
        _card("runs", "نوبت‌های ثبت‌شده", total_runs, "نوبت", "/imports"),
        _card("files", "فایل‌های متصل به دستگاه", total_files, "فایل", "/imports"),
        _card(
            "open_retests",
            "چرخه‌های رقیق‌سازی/تکرار باز",
            open_retests,
            "چرخه",
            "/review",
        ),
    ]
    return {
        "generated_at": now.isoformat(),
        "cards": cards,
        "items": items,
        "counts": {
            "instruments": Instrument.objects.count(),
            "runs": total_runs,
            "files": total_files,
            "open_retests": open_retests,
        },
    }


def reports_payload(now=None) -> dict:
    now = now or timezone.now()
    published = ReportVersion.objects.filter(status=ReportVersion.Status.PUBLISHED).count()
    drafts = ReportVersion.objects.filter(status=ReportVersion.Status.DRAFT).count()
    amendments = ReportVersion.objects.filter(revision__gt=1).count()
    downloads = ReportDownloadEvent.objects.count()
    approved_versions = ResultVersion.objects.filter(
        status=ResultVersion.Status.APPROVED, approved_at__isnull=False
    )
    durations = [
        (row.approved_at - row.created_at).total_seconds() / 86400
        for row in approved_versions
    ]
    average_approval = (
        f"{sum(durations) / len(durations):.1f}" if durations else None
    )
    bottlenecks = {
        "results_needing_review": results_needing_review().count(),
        "unmapped_files": files_with_unmapped_ids().count(),
        "files_without_method": files_without_method().count(),
        "samples_waiting": ReceptionSample.objects.filter(
            status__in=[ReceptionSample.Status.ACCEPTED, ReceptionSample.Status.QUEUED]
        ).count(),
    }
    cards = [
        _card("published", "گزارش منتشرشده", published, "گزارش", "/reports"),
        _card("drafts", "پیش‌نویس گزارش", drafts, "گزارش", "/reports"),
        _card("amendments", "اصلاحیه‌ها", amendments, "نسخه", "/reports"),
        _card("downloads", "دانلودهای ثبت‌شده", downloads, "دانلود", "/reports"),
        _card(
            "avg_approval_days",
            "میانگین روز تا تأیید نتیجه",
            average_approval if average_approval is not None else "نامشخص",
            "روز",
            "/reports",
        ),
        _card(
            "results_needing_review",
            "نتیجهٔ نیازمند بررسی",
            bottlenecks["results_needing_review"],
            "نتیجه",
            "/review?filter=needs_review",
        ),
        _card(
            "unmapped_files",
            "فایل با نگاشت تأییدنشده",
            bottlenecks["unmapped_files"],
            "فایل",
            "/imports?filter=unmapped",
        ),
    ]
    items = [
        _item(
            f"{row.report_number} r{row.revision}",
            row.get_kind_display(),
            row.get_status_display(),
            "/reports",
        )
        for row in ReportVersion.objects.order_by("-created_at", "-id")[:10]
    ]
    return {
        "generated_at": now.isoformat(),
        "cards": cards,
        "items": items,
        "counts": {
            "published": published,
            "drafts": drafts,
            "amendments": amendments,
            "downloads": downloads,
            "avg_approval_days": average_approval,
            **bottlenecks,
        },
    }


def data_quality_payload(now=None) -> dict:
    now = now or timezone.now()
    total_files = UploadedFile.objects.count()
    duplicates = UploadedFile.objects.filter(duplicate_of__isnull=False).count()
    parse_failed = UploadedFile.objects.filter(
        parse_status=UploadedFile.ParseStatus.FAILED
    ).count()
    mapping_total = SampleIdMapping.objects.count()
    mapping_approved = SampleIdMapping.objects.filter(
        status=SampleIdMapping.Status.APPROVED
    ).count()
    mapping_draft = mapping_total - mapping_approved
    success_rate = (
        f"{(mapping_approved / mapping_total) * 100:.1f}"
        if mapping_total
        else None
    )
    state_counts = {
        row["value_state"]: row["n"]
        for row in MeasuredValue.objects.values("value_state").annotate(n=Count("id"))
    }
    labels = dict(MeasuredValue.VALUE_STATE_CHOICES)
    numeric = state_counts.get("numeric", 0)
    total_values = sum(state_counts.values())
    non_numeric = total_values - numeric
    manual_changes = ResultVersion.objects.filter(version_no__gt=1).count()
    cards = [
        _card("files", "فایل‌های ثبت‌شده", total_files, "فایل", "/imports"),
        _card("duplicates", "فایل تکراری", duplicates, "فایل", "/imports"),
        _card(
            "parse_failed",
            "فایل با خطای پارس",
            parse_failed,
            "فایل",
            "/imports?filter=parse_failed",
        ),
        _card("non_numeric", "مقدار غیرعددی/خالی/مرزی", non_numeric, "مقدار", "/imports"),
        _card("manual_changes", "تغییر دستی نتیجه", manual_changes, "نسخه", "/review"),
        _card(
            "mapping_rate",
            "نرخ نگاشت تأییدشده",
            f"{success_rate}%" if success_rate is not None else "نامشخص",
            "درصد",
            "/imports?filter=unmapped",
            "نگاشت تأییدشده ÷ همهٔ نگاشت‌ها",
        ),
    ]
    items = [
        _item(labels.get(state, state), f"{count} مقدار", "", "/imports")
        for state, count in sorted(state_counts.items(), key=lambda pair: -pair[1])
        if state != "numeric"
    ]
    return {
        "generated_at": now.isoformat(),
        "cards": cards,
        "items": items,
        "counts": {
            "files": total_files,
            "duplicates": duplicates,
            "parse_failed": parse_failed,
            "total_values": total_values,
            "non_numeric": non_numeric,
            "manual_changes": manual_changes,
            "mapping_total": mapping_total,
            "mapping_approved": mapping_approved,
            "mapping_draft": mapping_draft,
            "mapping_success_rate": success_rate,
            "value_states": state_counts,
        },
    }


class _OpsView(APIView):
    permission_classes = (CanUseImports,)
    payload = staticmethod(lambda now=None: {})

    def get(self, request):
        return Response(self.payload())


class ReceptionDashboardView(_OpsView):
    payload = staticmethod(reception_payload)


class ManagementDashboardView(_OpsView):
    payload = staticmethod(management_payload)


class InstrumentsDashboardView(_OpsView):
    payload = staticmethod(instruments_payload)


class ReportsDashboardView(_OpsView):
    payload = staticmethod(reports_payload)


class DataQualityDashboardView(_OpsView):
    payload = staticmethod(data_quality_payload)


__all__ = [
    "DataQualityDashboardView",
    "InstrumentsDashboardView",
    "ManagementDashboardView",
    "ReceptionDashboardView",
    "ReportsDashboardView",
    "data_quality_payload",
    "instruments_payload",
    "management_payload",
    "reception_payload",
    "reports_payload",
]
