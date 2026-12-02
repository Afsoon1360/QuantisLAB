"""A09 — the method names the base wavelength; an ad hoc switch is refused."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.rules import services
from apps.rules.models import ImmutableVersionError, MethodWavelength

from ..fixtures.hypothetical_rules import add_wavelength, build_method

pytestmark = pytest.mark.django_db


def test_base_wavelength_comes_from_the_method(tm_user):
    method = build_method(actor=tm_user)
    add_wavelength(method, element="Cu", wavelength_nm="324.754")
    add_wavelength(method, element="Pb", wavelength_nm="220.353")

    assert services.base_wavelength(method, "Cu") == Decimal("324.754")
    assert services.base_wavelength(method, "Pb") == Decimal("220.353")


def test_a_missing_element_is_not_guessed(tm_user):
    method = build_method(actor=tm_user)
    add_wavelength(method, element="Cu")

    with pytest.raises(services.RulesError) as excinfo:
        services.base_wavelength(method, "Cd")

    assert excinfo.value.code == "wavelength_not_defined"


def test_approved_method_refuses_a_wavelength_change(tm_user, tm2_user):
    method = build_method(actor=tm_user)
    add_wavelength(method, element="Cu")
    services.approve_version(method, tm2_user)
    method.refresh_from_db()

    with pytest.raises(services.RulesError) as excinfo:
        services.set_base_wavelength(
            method,
            element="Cu",
            wavelength_nm=Decimal("327.396"),
            unit="nm",
            actor=tm2_user,
            reason="بهتر دیده شد",
        )

    assert excinfo.value.code == "version_locked"


def test_the_orm_cannot_add_a_wavelength_to_an_approved_method(tm_user, tm2_user):
    method = build_method(actor=tm_user)
    add_wavelength(method, element="Cu")
    services.approve_version(method, tm2_user)
    method.refresh_from_db()

    with pytest.raises(ImmutableVersionError):
        MethodWavelength.objects.create(
            method_version=method,
            element="Pb",
            base_wavelength_nm=Decimal("220.353"),
            unit="nm",
        )


def test_a_new_draft_carries_the_wavelengths_and_accepts_the_change(tm_user, tm2_user):
    method = build_method(actor=tm_user)
    add_wavelength(method, element="Cu", wavelength_nm="324.754")
    services.approve_version(method, tm2_user)
    method.refresh_from_db()

    draft = services.create_draft_from(method, actor=tm2_user, note="تغییر طول‌موج")
    services.set_base_wavelength(
        draft,
        element="Cu",
        wavelength_nm=Decimal("327.396"),
        unit="nm",
        actor=tm2_user,
        reason="طول‌موج جایگزین با حساسیت بالاتر",
    )

    assert draft.status == "draft"
    assert draft.wavelengths.get(element="Cu").base_wavelength_nm == Decimal("327.396")
    method.refresh_from_db()
    assert method.wavelengths.get(element="Cu").base_wavelength_nm == Decimal("324.754")
    assert method.wavelengths.get(element="Cu").reason == "HYPOTHETICAL APPROVED RULE - NOT LAB APPROVED"
