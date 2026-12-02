"""Jalali calendar helpers — conversion always comes from ``jdatetime`` (007 T007)."""
from __future__ import annotations

from datetime import date, datetime

import jdatetime
from django.utils import timezone


def _local_date(moment: datetime | date | None = None) -> date:
    if moment is None:
        moment = timezone.localtime()
    if isinstance(moment, datetime):
        if timezone.is_aware(moment):
            moment = timezone.localtime(moment)
        return moment.date()
    return moment


def jalali_date(moment: datetime | date | None = None) -> jdatetime.date:
    """The Jalali calendar date of a Gregorian moment, in the laboratory timezone."""
    return jdatetime.date.fromgregorian(date=_local_date(moment))


def jalali_month(moment: datetime | date | None = None) -> tuple[int, int]:
    """``(year, month)`` used both for the counter row and the number prefix."""
    value = jalali_date(moment)
    return value.year, value.month


def jalali_label(moment: datetime | date | None = None) -> str:
    value = jalali_date(moment)
    return f"{value.year:04d}-{value.month:02d}-{value.day:02d}"


def format_reception_number(year: int, month: int, sequence: int) -> str:
    return f"{year:04d}-{month:02d}-{sequence:04d}"


__all__ = [
    "format_reception_number",
    "jalali_date",
    "jalali_label",
    "jalali_month",
]
