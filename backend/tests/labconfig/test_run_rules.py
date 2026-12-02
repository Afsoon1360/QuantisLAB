"""Run creation, method attachment and file binding (010 US2)."""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from django.conf import settings

from apps.labconfig.models import LabConfigError
from apps.labconfig.services import (
    assign_method,
    attach_file,
    create_run,
    resolve_run_method,
)
from apps.rules.models import MethodVersion
from tests.accounts.helpers import make_user
from tests.fixtures.engine_data import make_file
from tests.fixtures.hypothetical_rules import build_method
from tests.labconfig.helpers import make_instrument, make_test_type

pytestmark = pytest.mark.django_db

TEHRAN = ZoneInfo(settings.TIME_ZONE)


def _at() -> datetime:
    return datetime(2026, 11, 22, 9, 0, tzinfo=TEHRAN)


def test_an_inactive_instrument_cannot_start_a_run():
    operator = make_user("run-op", role="operator")
    instrument = make_instrument(name="غیرفعال", model="OFF-1", active=False)
    test_type = make_test_type()

    with pytest.raises(LabConfigError) as caught:
        create_run(instrument=instrument, test_type=test_type, run_at=_at(), actor=operator)

    assert caught.value.code == "instrument_inactive"


def test_an_inactive_test_type_cannot_start_a_run():
    operator = make_user("run-op2", role="operator")

    with pytest.raises(LabConfigError) as caught:
        create_run(
            instrument=make_instrument(name="فعال", model="ON-1"),
            test_type=make_test_type(code="OLD", active=False),
            run_at=_at(),
            actor=operator,
        )

    assert caught.value.code == "test_type_inactive"


def test_a_draft_method_is_not_attached_to_a_run():
    operator = make_user("run-op3", role="operator")
    draft = build_method(status=MethodVersion.Status.DRAFT)

    with pytest.raises(LabConfigError) as caught:
        create_run(
            instrument=make_instrument(name="فعال۲", model="ON-2"),
            test_type=make_test_type(code="ICP2"),
            run_at=_at(),
            actor=operator,
            method_version=draft,
        )

    assert caught.value.code == "method_not_approved"


def test_an_approved_method_is_resolved_for_the_run():
    operator = make_user("run-op4", role="operator")
    approved = build_method(
        method_code="RUN-M1", status=MethodVersion.Status.APPROVED, execution_mode="off"
    )
    run = create_run(
        instrument=make_instrument(name="فعال۳", model="ON-3"),
        test_type=make_test_type(code="ICP3"),
        run_at=_at(),
        actor=operator,
        method_version=approved,
    )

    assert resolve_run_method(run) == approved


def test_resolve_returns_none_when_no_method_is_attached():
    operator = make_user("run-op5", role="operator")
    run = create_run(
        instrument=make_instrument(name="فعال۴", model="ON-4"),
        test_type=make_test_type(code="ICP4"),
        run_at=_at(),
        actor=operator,
    )

    assert resolve_run_method(run) is None


def test_a_file_binds_to_one_run_and_cannot_be_rebound_silently():
    operator = make_user("run-op6", role="operator")
    instrument = make_instrument(name="فعال۵", model="ON-5")
    test_type = make_test_type(code="ICP5")
    first = create_run(instrument=instrument, test_type=test_type, run_at=_at(), actor=operator)
    second = create_run(instrument=instrument, test_type=test_type, run_at=_at(), actor=operator)
    source = make_file(name="synthetic-run.xlsx", sha="b" * 64)

    attach_file(run=first, source_file=source, actor=operator)
    assert source.run_id == first.pk

    with pytest.raises(LabConfigError) as caught:
        attach_file(run=second, source_file=source, actor=operator)

    assert caught.value.code == "file_already_attached"


def test_assign_method_refuses_a_draft():
    manager = make_user("run-tm", role="technical_manager")
    operator = make_user("run-op7", role="operator")
    run = create_run(
        instrument=make_instrument(name="فعال۶", model="ON-6"),
        test_type=make_test_type(code="ICP6"),
        run_at=_at(),
        actor=operator,
    )

    with pytest.raises(LabConfigError):
        assign_method(run=run, method_version=build_method(status=MethodVersion.Status.DRAFT), actor=manager)
