"""Synthetic base-configuration rows (no real instrument data)."""
from __future__ import annotations

from apps.labconfig.models import Element, Instrument, Matrix, TestType, Unit


def make_instrument(
    *, name: str = "دستگاه آزمایشی", model: str = "MODEL-X", active: bool = True
) -> Instrument:
    return Instrument.objects.create(name=name, model=model, is_active=active)


def make_test_type(code: str = "ICP", active: bool = True) -> TestType:
    return TestType.objects.create(code=code, name="آزمون آزمایشی", is_active=active)


def make_element(symbol: str = "Cu", active: bool = True) -> Element:
    element, _ = Element.objects.get_or_create(
        symbol=symbol, defaults={"name": "مس", "is_active": active}
    )
    return element


def make_unit(code: str = "mg/L", active: bool = True) -> Unit:
    unit, _ = Unit.objects.get_or_create(
        code=code, defaults={"name": "میلی‌گرم بر لیتر", "is_active": active}
    )
    return unit


def make_matrix(name: str = "آب") -> Matrix:
    return Matrix.objects.create(name=name)
