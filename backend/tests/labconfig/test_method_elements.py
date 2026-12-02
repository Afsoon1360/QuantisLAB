"""Allowed elements per method: no duplicates, no inactive references (010 US3)."""
from __future__ import annotations

import pytest

from apps.labconfig.models import LabConfigError
from apps.labconfig.services import add_method_element
from tests.accounts.helpers import make_user
from tests.fixtures.hypothetical_rules import build_method
from tests.labconfig.helpers import make_element, make_unit

pytestmark = pytest.mark.django_db


def test_a_duplicate_element_in_one_method_is_refused():
    manager = make_user("element-tm", role="technical_manager")
    method = build_method(method_code="ELEM-1")
    element = make_element("Cu")
    unit = make_unit()
    add_method_element(method_version=method, element=element, unit=unit, actor=manager)

    with pytest.raises(LabConfigError) as caught:
        add_method_element(method_version=method, element=element, unit=unit, actor=manager)

    assert caught.value.code == "duplicate_element"


def test_an_inactive_unit_is_refused():
    manager = make_user("element-tm2", role="technical_manager")

    with pytest.raises(LabConfigError) as caught:
        add_method_element(
            method_version=build_method(method_code="ELEM-2"),
            element=make_element("Zn"),
            unit=make_unit("µg/L", active=False),
            actor=manager,
        )

    assert caught.value.code == "inactive_reference"


def test_two_elements_are_kept_in_display_order():
    manager = make_user("element-tm3", role="technical_manager")
    method = build_method(method_code="ELEM-3")
    add_method_element(
        method_version=method,
        element=make_element("Zn"),
        unit=make_unit(),
        actor=manager,
        display_order=2,
    )
    add_method_element(
        method_version=method,
        element=make_element("Cu"),
        unit=make_unit(),
        actor=manager,
        display_order=1,
    )

    symbols = list(method.elements.values_list("element__symbol", flat=True))

    assert symbols == ["Cu", "Zn"]


def test_a_method_element_change_is_recorded():
    manager = make_user("element-tm4", role="technical_manager")
    method = build_method(method_code="ELEM-4")

    link = add_method_element(
        method_version=method,
        element=make_element("Fe"),
        unit=make_unit(),
        actor=manager,
    )

    from apps.labconfig.models import SettingsChangeEvent

    assert SettingsChangeEvent.objects.filter(
        entity="method_element", entity_id=link.pk
    ).exists()
