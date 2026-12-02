"""Synthetic reporting fixtures: one source file, one computed result, one report set."""
from __future__ import annotations

import uuid
from dataclasses import dataclass

from apps.engine.models import ResultValue
from apps.engine.pipeline import process_file
from apps.imports.models import MeasuredValue
from apps.reporting.models import ResultSet, ResultVersion
from apps.rules.models import MethodVersion
from tests.fixtures.engine_data import add_value, make_file
from tests.fixtures.hypothetical_rules import build_method


@dataclass
class ReportData:
    source_file: object
    measured: MeasuredValue
    result: ResultValue
    result_set: ResultSet
    version: ResultVersion


def make_report_data(
    *,
    element: str = "Cu",
    raw: str = "9.80",
    unit: str = "mg/L",
    rows: int = 1,
) -> ReportData:
    """Build one approved report version without touching a real laboratory file."""
    token = uuid.uuid4().hex
    source = make_file(name=f"synthetic-report-{token}.xlsx", sha=token.ljust(64, "0"))
    method = build_method(
        method_code=f"RPT-{token[:8]}",
        status=MethodVersion.Status.APPROVED,
        execution_mode="off",
    )
    first = None
    for index in range(rows):
        reading, measured = add_value(
            source,
            element=element,
            raw=raw,
            unit=unit,
            row=2 + index,
            sample_id=f"s{index + 1}",
        )
        if first is None:
            first = measured
    process_file(source, method)
    result = ResultValue.objects.get(measured_value=first, method_version=method)
    result_set = ResultSet.objects.create(source_file=source, label=f"synthetic {token[:6]}")
    version = ResultVersion.objects.create(
        result=result,
        version_no=1,
        value=result.official_value,
        unit=unit,
        status=ResultVersion.Status.APPROVED,
        reason="ثبت اولیه (داده آزمایشی)",
    )
    return ReportData(
        source_file=source,
        measured=first,
        result=result,
        result_set=result_set,
        version=version,
    )
