"""T022 — a failure after the counter increment rolls back; no burned or duplicate number."""
from __future__ import annotations

import pytest
from django.db import transaction

from apps.samples.models import ReceptionCounter
from apps.samples.services import ReceptionPayload, accept_sample
from tests.samples.helpers import make_project

pytestmark = pytest.mark.django_db


def test_a_failed_reception_rolls_the_counter_back():
    project = make_project("SYN-ROLL")

    with pytest.raises(RuntimeError), transaction.atomic():
        accept_sample(ReceptionPayload(project=project, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000"))
        raise RuntimeError("شبیه‌سازی قطع ارتباط پس از افزایش شمارنده")

    counter = ReceptionCounter.objects.first()
    assert counter is None or counter.last_value == 0


def test_the_next_reception_after_a_failure_gets_the_same_number():
    project = make_project("SYN-ROLL2")
    accept_sample(ReceptionPayload(project=project, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000"))

    with pytest.raises(RuntimeError), transaction.atomic():
        accept_sample(ReceptionPayload(project=project, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000"))
        raise RuntimeError("خطای شبکه")

    sample = accept_sample(ReceptionPayload(project=project, origin="internal", bringer_name="SYN-BRINGER", bringer_phone="09120000000"))

    assert sample.reception_number == "1406-09-0002" or sample.reception_number.endswith("-0002")


def test_counter_rows_are_unique_per_month():
    from django.db import IntegrityError

    from apps.samples.models import ReceptionCounter as Counter

    Counter.objects.create(year=1405, month=9, last_value=3)

    with pytest.raises(IntegrityError), transaction.atomic():
        Counter.objects.create(year=1405, month=9, last_value=4)
