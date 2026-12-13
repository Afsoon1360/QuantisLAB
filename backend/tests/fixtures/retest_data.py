"""Synthetic samples, readings and methods for the retest tests (016).

Every value is invented and labelled; no laboratory file or customer sample is used.
"""
from __future__ import annotations

import itertools

from apps.imports.models import MeasuredValue, RunReading, Sample
from apps.rules.models import MethodVersion
from tests.fixtures.engine_data import add_value, make_file
from tests.fixtures.hypothetical_rules import build_limit, build_method

_counter = itertools.count(1)


def synthetic_sample(code: str | None = None) -> Sample:
    return Sample.objects.create(code=code or f"SYN-RT-{next(_counter):03d}")


def synthetic_reading(
    *,
    source_file=None,
    element: str = "Cu",
    raw: str = "12.40",
    unit: str = "mg/L",
    row: int = 1,
    sample_id: str = "s1",
) -> tuple[RunReading, MeasuredValue]:
    uploaded = source_file or make_file(name=f"synthetic-retest-{row}.xlsx")
    return add_value(
        uploaded,
        element=element,
        raw=raw,
        unit=unit,
        row=row,
        sample_id=sample_id,
    )


def approved_method(
    *,
    method_code: str | None = None,
    version_number: int = 1,
    low: str | None = "0.01",
    high: str | None = "5.00",
) -> MethodVersion:
    """A synthetic approved method with report limits; not a laboratory method."""
    method = build_method(
        method_code=method_code or f"HYP-RT-{next(_counter):03d}",
        version_number=version_number,
    )
    if low is not None:
        build_limit(method, element="Cu", limit_kind="low_report", value=low)
    if high is not None:
        build_limit(method, element="Cu", limit_kind="high_linear", value=high)
    method.status = MethodVersion.Status.APPROVED
    method.save()
    return method
