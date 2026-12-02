"""A33 — time interpolation is only between valid controls; never extrapolated."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.engine.corrections import interpolate_factor
from apps.engine.errors import EngineError

pytestmark = pytest.mark.django_db


def test_interpolation_inside_the_window_is_linear():
    points = [(Decimal("0"), Decimal("1.0")), (Decimal("10"), Decimal("1.2"))]

    assert interpolate_factor(points, Decimal("5")) == Decimal("1.10000000000000000000000000")


@pytest.mark.parametrize("at", [Decimal("-1"), Decimal("11")])
def test_extrapolation_is_refused(at):
    points = [(Decimal("0"), Decimal("1.0")), (Decimal("10"), Decimal("1.2"))]

    with pytest.raises(EngineError) as excinfo:
        interpolate_factor(points, at)

    assert excinfo.value.code == "no_extrapolation"


def test_a_single_control_is_not_enough():
    with pytest.raises(EngineError) as excinfo:
        interpolate_factor([(Decimal("0"), Decimal("1.0"))], Decimal("0"))

    assert excinfo.value.code == "insufficient_controls"
