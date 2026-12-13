"""A10/A19 — no silent replacement of a reading or a result (016 US3)."""
from __future__ import annotations

from decimal import Decimal

import pytest

from apps.engine.errors import EngineError
from apps.engine.models import ImmutableTraceError, ResultValue
from apps.engine.pipeline import process_file
from apps.imports.models import SampleIdMapping
from apps.reporting.templates_config import CUSTOMER_COLUMNS, INTERNAL_EXTRA_COLUMNS
from apps.reporting.services.exporter import _retest_notes
from apps.retest import services
from apps.retest.models import RetestError
from tests.accounts.helpers import auth_client
from tests.fixtures.engine_data import add_value, make_file
from tests.fixtures.hypothetical_rules import build_method
from tests.fixtures.retest_data import approved_method, synthetic_reading, synthetic_sample

pytestmark = pytest.mark.django_db


def test_reprocessing_with_a_new_rule_version_keeps_the_old_result():
    method_v1 = approved_method(method_code="HYP-RT-REPRO", version_number=1)
    method_v2 = approved_method(method_code="HYP-RT-REPRO", version_number=2)
    uploaded = make_file(name="synthetic-reprocess.xlsx", sha="b" * 64)
    _reading, measured = add_value(uploaded, raw="9.80")

    process_file(uploaded, method_v1)
    first = ResultValue.objects.get(measured_value=measured, method_version=method_v1)
    first_official = first.official_value

    process_file(uploaded, method_v2)

    assert ResultValue.objects.filter(measured_value=measured).count() == 2
    first.refresh_from_db()
    assert first.official_value == first_official
    assert ResultValue.objects.filter(
        measured_value=measured, method_version=method_v2
    ).exists()


def test_a_stored_result_value_is_not_overwritten():
    method = approved_method(method_code="HYP-RT-IMMUTABLE")
    uploaded = make_file(name="synthetic-immutable.xlsx", sha="c" * 64)
    _reading, measured = add_value(uploaded, raw="9.80")
    process_file(uploaded, method)
    result = ResultValue.objects.get(measured_value=measured, method_version=method)

    result.official_value = Decimal("0.00")
    with pytest.raises(ImmutableTraceError):
        result.save()


def test_a_closed_cycle_takes_no_new_record(operator_user):
    cycle = services.open_cycle(actor=operator_user, sample=synthetic_sample())
    reading, _measured = synthetic_reading()

    with pytest.raises(RetestError) as excinfo:
        services.close_cycle(cycle, actor=operator_user, reason="پایان کار")

    assert excinfo.value.code == "cycle_without_result"

    request = services.request_retest(
        actor=operator_user,
        cycle=cycle,
        base_reading=reading,
        element="Cu",
        reason="خارج از محدودهٔ خطی",
    )
    services.record_retest_reading(actor=operator_user, request=request, value="1.21", unit="mg/L")
    closed = services.close_cycle(cycle, actor=operator_user, reason="قرائت مجدد ثبت شد.")

    assert closed.status == "closed"
    assert closed.closed_at is not None
    assert closed.close_reason == "قرائت مجدد ثبت شد."

    with pytest.raises(RetestError) as second:
        services.record_dilution(
            actor=operator_user,
            cycle=cycle,
            base_reading=reading,
            element="Cu",
            observed_value="12.40",
            unit="mg/L",
            dilution_factor="10",
            reason="دیر رسیده",
        )
    assert second.value.code == "cycle_closed"


def test_the_api_refuses_to_close_without_a_reading(operator_user):
    cycle = services.open_cycle(actor=operator_user, sample=synthetic_sample())

    response = auth_client(operator_user).post(
        f"/api/retest/cycles/{cycle.pk}/close",
        {"reason": "پایان کار"},
        format="json",
    )

    assert response.status_code == 409
    assert response.data["code"] == "cycle_without_result"


def test_the_engine_still_requires_an_approved_method():
    # A round of the cycle never turns a rule version into an approved one.
    method = build_method(method_code="HYP-RT-DRAFT")
    uploaded = make_file(name="synthetic-draft.xlsx", sha="d" * 64)
    add_value(uploaded)

    with pytest.raises(EngineError):
        process_file(uploaded, method)


def test_the_report_shows_the_selected_reading_and_the_dilution(operator_user, tm_user):
    uploaded = make_file(name="synthetic-provenance.xlsx", sha="e" * 64)
    first, _m1 = add_value(uploaded, raw="12.40", row=1, sample_id="s1")
    second, _m2 = add_value(uploaded, raw="1.21", row=2, sample_id="s1")
    sample = synthetic_sample()
    SampleIdMapping.objects.create(
        source_file=uploaded,
        raw_text="s1",
        sample=sample,
        status=SampleIdMapping.Status.APPROVED,
    )
    cycle = services.open_cycle(actor=operator_user, sample=sample)
    services.record_dilution(
        actor=operator_user,
        cycle=cycle,
        base_reading=first,
        element="Cu",
        observed_value="12.40",
        unit="mg/L",
        dilution_factor="10",
        reason="خارج از محدودهٔ خطی",
    )
    services.select_reading(
        actor=tm_user,
        cycle=cycle,
        selected_reading=second,
        element="Cu",
        reason="قرائت پس از رقیق‌سازی معتبر است.",
    )

    provenance = services.provenance_for_file(uploaded)[("s1", "Cu")]

    assert provenance["selected_reading_id"] == second.pk
    assert provenance["dilution_factor"] == "10.000000"
    assert services.report_provenance(uploaded, "s1", "Cu")["selected_row"] == 2
    assert services.report_provenance(uploaded, "unknown", "Cu") is None


def test_the_internal_sheet_has_the_two_retest_columns_and_the_customer_sheet_does_not():
    assert INTERNAL_EXTRA_COLUMNS[-2:] == ("Reading source", "Dilution")
    assert "Reading source" not in CUSTOMER_COLUMNS
    assert "Dilution" not in CUSTOMER_COLUMNS


def test_the_retest_notes_are_empty_without_a_recorded_selection():
    assert _retest_notes({}, "s1", []) == ("", "")


def test_a_cycle_does_not_accept_a_second_open_row_for_the_same_sample(operator_user):
    sample = synthetic_sample()

    first = services.open_cycle(actor=operator_user, sample=sample)
    second = services.open_cycle(actor=operator_user, sample=sample)

    assert first.pk == second.pk
