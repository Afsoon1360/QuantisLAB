"""Report issuing: build the file, store it privately and version the report (006 US3)."""
from __future__ import annotations

from typing import Any

from django.db import transaction
from django.db.models import Max

from ..models import ExportTemplate, ReportVersion, ResultSet
from .exporter import build_workbook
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
            template=template,
            issued_by=actor if getattr(actor, "is_authenticated", False) else None,
        )


__all__ = ["IssueError", "issue_report", "next_revision"]
