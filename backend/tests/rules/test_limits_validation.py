"""A10/A14 — the four measurement limits stay separate, validated and versioned (015)."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.rules import limits as limit_rules
from apps.rules import services
from apps.rules.models import ImmutableVersionError, MeasurementLimit, MethodVersion
from tests.accounts.helpers import auth_client
from tests.fixtures.hypothetical_rules import build_limit, build_method

pytestmark = pytest.mark.django_db


def _approved_with_limit(**limit_kwargs) -> MethodVersion:
    method = build_method(status=MethodVersion.Status.DRAFT)
    build_limit(method, **limit_kwargs)
    method.status = MethodVersion.Status.APPROVED
    method.save()
    return method


def test_a_limit_without_a_unit_is_refused(tm_user):
    method = build_method(actor=tm_user)

    with pytest.raises(services.RulesError) as excinfo:
        limit_rules.set_limit(
            method,
            actor=tm_user,
            element="Cu",
            limit_kind="low_report",
            value="0.01",
            unit="",
        )

    assert excinfo.value.code == "unit_required"
    assert MeasurementLimit.objects.count() == 0


def test_the_four_kinds_of_one_element_share_one_unit(tm_user):
    method = build_method(actor=tm_user)
    limit_rules.set_limit(
        method,
        actor=tm_user,
        element="Cu",
        limit_kind="low_report",
        value="0.01",
        unit="mg/L",
    )

    with pytest.raises(services.RulesError) as excinfo:
        limit_rules.set_limit(
            method,
            actor=tm_user,
            element="Cu",
            limit_kind="mdl",
            value="0.002",
            unit="µg/L",
        )

    assert excinfo.value.code == "unit_mismatch"


def test_a_lower_limit_above_the_upper_limit_is_refused(tm_user):
    method = build_method(actor=tm_user)
    limit_rules.set_limit(
        method,
        actor=tm_user,
        element="Cu",
        limit_kind="high_linear",
        value="5.00",
        unit="mg/L",
    )

    with pytest.raises(services.RulesError) as excinfo:
        limit_rules.set_limit(
            method,
            actor=tm_user,
            element="Cu",
            limit_kind="low_report",
            value="6.00",
            unit="mg/L",
        )

    assert excinfo.value.code == "limit_order_invalid"
    assert not MeasurementLimit.objects.filter(limit_kind="low_report").exists()


def test_mdl_above_loq_is_refused(tm_user):
    method = build_method(actor=tm_user)
    limit_rules.set_limit(
        method,
        actor=tm_user,
        element="Cu",
        limit_kind="loq",
        value="0.01",
        unit="mg/L",
    )

    with pytest.raises(services.RulesError) as excinfo:
        limit_rules.set_limit(
            method,
            actor=tm_user,
            element="Cu",
            limit_kind="mdl",
            value="0.02",
            unit="mg/L",
        )

    assert excinfo.value.code == "limit_order_invalid"


def test_a_negative_limit_value_is_refused(tm_user):
    method = build_method(actor=tm_user)

    with pytest.raises(services.RulesError) as excinfo:
        limit_rules.set_limit(
            method,
            actor=tm_user,
            element="Cu",
            limit_kind="low_report",
            value="-1",
            unit="mg/L",
        )

    assert excinfo.value.code == "invalid_limit_value"


def test_resaving_the_same_kind_updates_one_row(tm_user):
    method = build_method(actor=tm_user)
    for value in ("0.01", "0.02"):
        limit_rules.set_limit(
            method,
            actor=tm_user,
            element="Cu",
            limit_kind="low_report",
            value=value,
            unit="mg/L",
        )

    rows = MeasurementLimit.objects.filter(method_version=method, element="Cu")

    assert rows.count() == 1
    assert rows.get().value == Decimal("0.02")


def test_the_label_is_neutral_until_the_meaning_is_confirmed(tm_user):
    method = build_method(actor=tm_user)

    row = limit_rules.set_limit(
        method,
        actor=tm_user,
        element="Cu",
        limit_kind="mdl",
        value="0.002",
        unit="mg/L",
    )
    assert limit_rules.limit_label(row) == limit_rules.NEUTRAL_LABEL

    row = limit_rules.set_limit(
        method,
        actor=tm_user,
        element="Cu",
        limit_kind="mdl",
        value="0.002",
        unit="mg/L",
        meaning_confirmed=True,
    )

    assert limit_rules.limit_label(row) == "حد تشخیص (MDL)"


def test_an_approved_version_takes_no_new_limit(tm_user):
    method = _approved_with_limit(element="Cu")

    with pytest.raises(services.RulesError) as excinfo:
        limit_rules.set_limit(
            method,
            actor=tm_user,
            element="Cu",
            limit_kind="high_linear",
            value="5.00",
            unit="mg/L",
        )
    assert excinfo.value.code == "version_locked"

    with pytest.raises(ImmutableVersionError):
        build_limit(method, element="Pb", unit="mg/L")


def test_the_api_needs_the_technical_manager(tm_user, operator_user):
    method = build_method(actor=tm_user)
    url = f"/api/rules/methods/{method.pk}/limits"
    payload = {
        "element": "Cu",
        "limit_kind": "low_report",
        "value": "0.01",
        "unit": "mg/L",
    }

    denied = auth_client(operator_user).post(url, payload, format="json")

    assert denied.status_code == 403
    assert MeasurementLimit.objects.count() == 0

    allowed = auth_client(tm_user).post(url, payload, format="json")

    assert allowed.status_code == 201
    entry = allowed.data["limits"][0]
    assert entry["limit_kind"] == "low_report"
    assert entry["value"] == "0.0100000000"
    assert entry["label"] == limit_rules.NEUTRAL_LABEL
    assert entry["meaning_confirmed"] is False


def test_the_api_refuses_more_than_six_significant_digits(tm_user):
    method = build_method(actor=tm_user)

    response = auth_client(tm_user).post(
        f"/api/rules/methods/{method.pk}/number-policy",
        {"element": "Cu", "significant_digits": 7},
        format="json",
    )

    assert response.status_code == 400


def test_the_api_refuses_a_limit_on_an_approved_version(tm_user):
    method = _approved_with_limit(element="Cu")

    response = auth_client(tm_user).post(
        f"/api/rules/methods/{method.pk}/limits",
        {
            "element": "Cu",
            "limit_kind": "high_linear",
            "value": "5.00",
            "unit": "mg/L",
        },
        format="json",
    )

    assert response.status_code == 409
    assert response.data["code"] == "version_locked"
