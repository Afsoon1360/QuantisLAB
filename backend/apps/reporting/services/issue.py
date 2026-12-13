"""Report issuing: build the file, store it privately and version the report (006 US3)."""
from __future__ import annotations

from typing import Any

from django.db import transaction
from django.db.models import Max

from apps.rules import limits as limit_rules

from ..models import ExportTemplate, ReportVersion, ResultSet
from .exporter import _approved_versions, build_workbook
from .storage import save_report_file


class IssueError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def next_revision(result_set: ResultSet, report_number: str) -> int:
    latest = ReportVersion.objects.filter(report_number=report_number).aggregate(
        value=Max("revision")
    )["value"]
    return 1 if latest is None else latest + 1


def _limit_gate(versions: list) -> dict:
    """Freeze this day's limits and refuse to publish an element without one (FR-008)."""
    by_method: dict = {}
    for version in versions:
        method = version.result.method_version
        by_method.setdefault(method.pk, (method, set()))[1].add(version.result.element)

    missing: list[str] = []
    snapshot: dict = {"methods": {}}
    for method, elements in by_method.values():
        absent = limit_rules.missing_report_limits(method, sorted(elements))
        missing.extend(f"{method.method_code}/{element}" for element in absent)
        snapshot["methods"][str(method.pk)] = limit_rules.snapshot_limits(
            method, sorted(elements)
        )
    if missing:
        raise IssueError(
            "limit_not_defined",
            "حد پایین گزارش برای این عناصر ثبت نشده است؛ گزارش رسمی ساخته نمی‌شود: "
            + ", ".join(missing),
        )
    return snapshot


def issue_report(
    *,
    result_set: ResultSet,
    actor: Any,
    kind: str = ReportVersion.Kind.CUSTOMER,
    report_number: str | None = None,
    template: ExportTemplate | None = None,
) -> ReportVersion:
    """Create an immutable, published report version with its SHA-256."""
    number = (report_number or f"RPT-{result_set.pk:04d}").strip()
    if not number:
        raise IssueError("report_number_required", "شمارهٔ گزارش اجباری است.")
    versions = _approved_versions(result_set)
    snapshot = _limit_gate(versions)
    data = build_workbook(result_set, kind=kind, template=template)
    revision = next_revision(result_set, number)
    name = f"{number}-r{revision}-{kind}.xlsx"
    path, digest = save_report_file(data, name=name)
    with transaction.atomic():
        return ReportVersion.objects.create(
            result_set=result_set,
            report_number=number,
            revision=revision,
            kind=kind,
            status=ReportVersion.Status.PUBLISHED,
            file_name=name,
            file_path=str(path),
            file_sha256=digest,
            limits_snapshot=snapshot,
            template=template,
            issued_by=actor if getattr(actor, "is_authenticated", False) else None,
        )


__all__ = ["IssueError", "issue_report", "next_revision"]
