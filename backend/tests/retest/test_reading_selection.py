"""A10/US2 — the valid reading needs a reason and keeps the other one (016)."""
from __future__ import annotations

import pytest

from apps.imports.models import RunReading
from apps.retest import services
from apps.retest.models import ReadingSelection, RetestError
from tests.accounts.helpers import auth_client
from tests.fixtures.retest_data import synthetic_reading, synthetic_sample

pytestmark = pytest.mark.django_db


def test_the_second_reading_is_selected_and_the_first_stays(operator_user, tm_user):
    cycle = services.open_cycle(actor=operator_user, sample=synthetic_sample())
    first, _m1 = synthetic_reading(raw="12.40", row=1, sample_id="s1")
    second, _m2 = synthetic_reading(raw="1.21", row=2, sample_id="s1")

    selection = services.select_reading(
        actor=tm_user,
        cycle=cycle,
        selected_reading=second,
        element="Cu",
        reason="قرائت دوم پس از رقیق‌سازی ۱۰ برابر در دامنهٔ خطی است.",
        superseded_reading=first,
    )

    assert selection.selected_reading_id == second.pk
    assert selection.superseded_reading_id == first.pk
    assert selection.actor_id == tm_user.pk
    assert RunReading.objects.filter(pk__in=[first.pk, second.pk]).count() == 2
    assert services.active_selection(cycle, "Cu").selected_reading_id == second.pk


def test_a_new_selection_supersedes_instead_of_deleting(operator_user, tm_user):
    cycle = services.open_cycle(actor=operator_user, sample=synthetic_sample())
    first, _m1 = synthetic_reading(raw="12.40", row=1)
    second, _m2 = synthetic_reading(raw="1.21", row=2)
    third, _m3 = synthetic_reading(raw="1.19", row=3)

    services.select_reading(
        actor=tm_user,
        cycle=cycle,
        selected_reading=second,
        element="Cu",
        reason="قرائت دوم معتبر است.",
    )
    services.select_reading(
        actor=tm_user,
        cycle=cycle,
        selected_reading=third,
        element="Cu",
        reason="قرائت سوم تکرار بهتری دارد.",
    )

    assert ReadingSelection.objects.filter(cycle=cycle, element="Cu").count() == 2
    active = ReadingSelection.objects.get(cycle=cycle, superseded_at__isnull=True)
    assert active.selected_reading_id == third.pk
    superseded = ReadingSelection.objects.get(cycle=cycle, superseded_at__isnull=False)
    assert superseded.selected_reading_id == second.pk
    assert superseded.superseded_at is not None


def test_selecting_the_same_reading_twice_is_refused(operator_user, tm_user):
    cycle = services.open_cycle(actor=operator_user, sample=synthetic_sample())
    reading, _measured = synthetic_reading()

    services.select_reading(
        actor=tm_user,
        cycle=cycle,
        selected_reading=reading,
        element="Cu",
        reason="تنها قرائت موجود.",
    )

    with pytest.raises(RetestError) as excinfo:
        services.select_reading(
            actor=tm_user,
            cycle=cycle,
            selected_reading=reading,
            element="Cu",
            reason="دوباره ثبت شود.",
        )

    assert excinfo.value.code == "reading_already_selected"


def test_a_selection_without_a_reason_is_refused(operator_user, tm_user):
    cycle = services.open_cycle(actor=operator_user, sample=synthetic_sample())
    reading, _measured = synthetic_reading()

    with pytest.raises(RetestError) as excinfo:
        services.select_reading(
            actor=tm_user,
            cycle=cycle,
            selected_reading=reading,
            element="Cu",
            reason="",
        )

    assert excinfo.value.code == "selection_reason_required"
    assert ReadingSelection.objects.count() == 0


def test_a_selection_row_is_not_rewritten_or_deleted(operator_user, tm_user):
    cycle = services.open_cycle(actor=operator_user, sample=synthetic_sample())
    reading, _measured = synthetic_reading()
    selection = services.select_reading(
        actor=tm_user,
        cycle=cycle,
        selected_reading=reading,
        element="Cu",
        reason="تنها قرائت موجود.",
    )

    selection.reason = "دلیل تازه"
    with pytest.raises(RetestError):
        selection.save()
    with pytest.raises(RetestError):
        selection.delete()


def test_the_api_refuses_a_selection_without_a_reason(operator_user, tm_user):
    cycle = services.open_cycle(actor=operator_user, sample=synthetic_sample())
    reading, _measured = synthetic_reading()

    response = auth_client(tm_user).post(
        "/api/retest/select",
        {
            "cycle_id": cycle.pk,
            "element": "Cu",
            "selected_reading_id": reading.pk,
            "reason": "",
        },
        format="json",
    )

    assert response.status_code == 400
    assert ReadingSelection.objects.count() == 0


def test_an_operator_cannot_select_the_valid_reading(operator_user):
    cycle = services.open_cycle(actor=operator_user, sample=synthetic_sample())
    reading, _measured = synthetic_reading()

    response = auth_client(operator_user).post(
        "/api/retest/select",
        {
            "cycle_id": cycle.pk,
            "element": "Cu",
            "selected_reading_id": reading.pk,
            "reason": "قرائت دوم معتبر است.",
        },
        format="json",
    )

    assert response.status_code == 403
    assert ReadingSelection.objects.count() == 0


def test_the_api_returns_the_selection_with_provenance(operator_user, tm_user):
    cycle = services.open_cycle(actor=operator_user, sample=synthetic_sample())
    first, _m1 = synthetic_reading(raw="12.40", row=1)
    second, _m2 = synthetic_reading(raw="1.21", row=2)

    response = auth_client(tm_user).post(
        "/api/retest/select",
        {
            "cycle_id": cycle.pk,
            "element": "Cu",
            "selected_reading_id": second.pk,
            "superseded_reading_id": first.pk,
            "reason": "قرائت دوم پس از رقیق‌سازی معتبر است.",
        },
        format="json",
    )

    assert response.status_code == 201
    entry = response.data["selections"][0]
    assert entry["selected_reading_id"] == second.pk
    assert entry["superseded_reading_id"] == first.pk
    assert entry["is_active"] is True
    provenance = response.data["provenance"][0]
    assert provenance["selected_row"] == 2
    assert provenance["selection_reason"]
