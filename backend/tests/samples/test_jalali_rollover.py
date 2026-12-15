"""A16 — the counter follows the Jalali month and restarts at 0001."""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from django.conf import settings

from apps.samples.services import ReceptionPayload, accept_sample, jalali_label, jalali_month
from tests.samples.helpers import make_project

pytestmark = pytest.mark.django_db

TEHRAN = ZoneInfo(settings.TIME_ZONE)


def _at(year: int, month: int, day: int, hour: int = 10, minute: int = 0) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=TEHRAN)


def test_jalali_month_conversion_uses_the_library():
    assert jalali_month(_at(2026, 11, 21, 23, 30)) == (1405, 8)
    assert jalali_month(_at(2026, 11, 22, 0, 30)) == (1405, 9)
    assert jalali_label(_at(2026, 11, 22)) == "1405-09-01"


def test_the_first_sample_of_a_new_month_restarts_at_0001():
    project = make_project()
    last_of_aban = accept_sample(
        ReceptionPayload(project=project, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000", accepted_at=_at(2026, 11, 21))
    )
    assert last_of_aban.reception_number.endswith("-0001")

    for _ in range(3):
        accept_sample(
            ReceptionPayload(project=project, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000", accepted_at=_at(2026, 11, 21))
        )
    fourth = accept_sample(
        ReceptionPayload(project=project, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000", accepted_at=_at(2026, 11, 21))
    )
    assert fourth.reception_number == "1405-08-0005"

    first_of_azar = accept_sample(
        ReceptionPayload(project=project, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000", accepted_at=_at(2026, 11, 22))
    )

    assert first_of_azar.reception_number == "1405-09-0001"
    assert first_of_azar.jalali_month == 9


def test_the_next_year_starts_a_fresh_counter():
    project = make_project()
    accept_sample(
        ReceptionPayload(project=project, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000", accepted_at=_at(2026, 12, 22))
    )
    sample = accept_sample(
        ReceptionPayload(project=project, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000", accepted_at=_at(2027, 3, 21))
    )

    assert sample.reception_number == "1406-01-0001"


def test_a_second_of_the_new_month_belongs_to_the_new_month():
    project = make_project()
    accept_sample(
        ReceptionPayload(project=project, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000", accepted_at=_at(2026, 11, 21, 23, 59))
    )
    sample = accept_sample(
        ReceptionPayload(project=project, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000", accepted_at=_at(2026, 11, 22, 0, 0))
    )

    assert sample.reception_number == "1405-09-0001"
