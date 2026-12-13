"""A10 — a dilution keeps its factor, reason and the first reading (016 US1)."""
from __future__ import annotations

from decimal import Decimal

import pytest
from django.db.models.deletion import ProtectedError

from apps.retest import services
from apps.retest.models import DilutionEvent, RetestError
from tests.accounts.helpers import auth_client
from tests.fixtures.retest_data import approved_method, synthetic_reading, synthetic_sample

pytestmark = pytest.mark.django_db


def _cycle(actor, **kwargs):
    return services.open_cycle(actor=actor, sample=synthetic_sample(), **kwargs)


def test_a_zero_dilution_factor_is_refused(operator_user):
    cycle = _cycle(operator_user)
    reading, _measured = synthetic_reading()

    with pytest.raises(RetestError) as excinfo:
        services.record_dilution(
            actor=operator_user,
            cycle=cycle,
            base_reading=reading,
            element="Cu",
            observed_value="12.40",
            unit="mg/L",
            dilution_factor="0",
            reason="خارج از محدودهٔ خطی",
        )

    assert excinfo.value.code == "invalid_dilution_factor"
    assert DilutionEvent.objects.count() == 0


def test_a_negative_dilution_factor_is_refused(operator_user):
    cycle = _cycle(operator_user)
    reading, _measured = synthetic_reading()

    with pytest.raises(RetestError) as excinfo:
        services.record_dilution(
            actor=operator_user,
            cycle=cycle,
            base_reading=reading,
            element="Cu",
            observed_value="12.40",
            unit="mg/L",
            dilution_factor="-5",
            reason="خارج از محدودهٔ خطی",
        )

    assert excinfo.value.code == "invalid_dilution_factor"


def test_a_dilution_without_a_unit_or_a_reason_is_refused(operator_user):
    cycle = _cycle(operator_user)
    reading, _measured = synthetic_reading()

    with pytest.raises(RetestError) as unit_error:
        services.record_dilution(
            actor=operator_user,
            cycle=cycle,
            base_reading=reading,
            element="Cu",
            observed_value="12.40",
            unit=" ",
            dilution_factor="10",
            reason="خارج از محدودهٔ خطی",
        )
    assert unit_error.value.code == "unit_required"

    with pytest.raises(RetestError) as reason_error:
        services.record_dilution(
            actor=operator_user,
            cycle=cycle,
            base_reading=reading,
            element="Cu",
            observed_value="12.40",
            unit="mg/L",
            dilution_factor="10",
            reason="  ",
        )
    assert reason_error.value.code == "dilution_reason_required"


def test_the_first_reading_is_kept_and_linked(operator_user):
    cycle = _cycle(operator_user)
    reading, measured = synthetic_reading(element="Cu", raw="12.40")
    raw_before = measured.raw_text
    numeric_before = measured.numeric_value

    event = services.record_dilution(
        actor=operator_user,
        cycle=cycle,
        base_reading=reading,
        element="Cu",
        observed_value="12.40",
        unit="mg/L",
        dilution_factor="10",
        reason="خارج از محدودهٔ خطی",
    )

    assert event.base_reading_id == reading.pk
    assert event.actor_id == operator_user.pk
    assert event.dilution_factor == Decimal("10")
    measured.refresh_from_db()
    reading.refresh_from_db()
    assert measured.raw_text == raw_before
    assert measured.numeric_value == numeric_before
    assert reading.pk == event.base_reading_id


def test_the_first_reading_cannot_be_deleted(operator_user):
    cycle = _cycle(operator_user)
    reading, _measured = synthetic_reading()
    services.record_dilution(
        actor=operator_user,
        cycle=cycle,
        base_reading=reading,
        element="Cu",
        observed_value="12.40",
        unit="mg/L",
        dilution_factor="10",
        reason="خارج از محدودهٔ خطی",
    )

    with pytest.raises(ProtectedError):
        reading.delete()


def test_a_dilution_event_is_append_only(operator_user):
    cycle = _cycle(operator_user)
    reading, _measured = synthetic_reading()
    event = services.record_dilution(
        actor=operator_user,
        cycle=cycle,
        base_reading=reading,
        element="Cu",
        observed_value="12.40",
        unit="mg/L",
        dilution_factor="10",
        reason="خارج از محدودهٔ خطی",
    )

    event.dilution_factor = Decimal("100")
    with pytest.raises(RetestError):
        event.save()


def test_a_dilution_below_the_high_limit_is_recorded_with_a_warning(operator_user):
    method = approved_method(high="5.00")
    cycle = _cycle(operator_user, method_version=method)
    reading, _measured = synthetic_reading(raw="1.20")

    event = services.record_dilution(
        actor=operator_user,
        cycle=cycle,
        base_reading=reading,
        element="Cu",
        observed_value="1.20",
        unit="mg/L",
        dilution_factor="2",
        reason="بررسی دامنه",
    )

    assert event.warnings[0] == "observed_within_limits"
    assert DilutionEvent.objects.count() == 1


def test_the_api_refuses_a_zero_factor_with_400(operator_user):
    cycle = _cycle(operator_user)
    reading, _measured = synthetic_reading()

    response = auth_client(operator_user).post(
        "/api/retest/dilutions",
        {
            "cycle_id": cycle.pk,
            "base_reading_id": reading.pk,
            "element": "Cu",
            "observed_value": "12.40",
            "unit": "mg/L",
            "dilution_factor": "0",
            "reason": "خارج از محدودهٔ خطی",
        },
        format="json",
    )

    assert response.status_code == 400
    assert response.data["code"] == "invalid_dilution_factor"


def test_an_anonymous_user_cannot_record_a_dilution():
    response = auth_client(type("Anonymous", (), {"is_authenticated": False})()).post(
        "/api/retest/dilutions", {}, format="json"
    )

    assert response.status_code in (401, 403)
