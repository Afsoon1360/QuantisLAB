"""A15 — fifty parallel receptions never share a number (007 US1)."""
from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from django.conf import settings
from django.db import connection, connections

from apps.samples.models import Sample
from apps.samples.services import ReceptionPayload, accept_sample
from tests.samples.helpers import make_project

pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.skipif(
        connection.vendor == "sqlite",
        reason=(
            "select_for_update row locks do not exist in SQLite; A15 is verified on "
            "PostgreSQL, the production engine"
        ),
    ),
]

TEHRAN = ZoneInfo(settings.TIME_ZONE)


def test_fifty_parallel_receptions_produce_fifty_distinct_numbers():
    project = make_project("SYN-CONC")
    accepted_at = datetime(2026, 11, 22, 9, 0, tzinfo=TEHRAN)
    barrier = threading.Barrier(50)
    numbers: list[str] = []
    errors: list[BaseException] = []
    lock = threading.Lock()

    def receive() -> None:
        try:
            barrier.wait(timeout=30)
            sample = accept_sample(
                ReceptionPayload(
                    project=project,
                    origin="internal",
                    bringer_name="SYN-BRINGER",
                    bringer_phone="09120000000",
                    accepted_at=accepted_at
                )
            )
            with lock:
                numbers.append(sample.reception_number)
        except BaseException as exc:  # noqa: BLE001 - reported by the assertion below
            with lock:
                errors.append(exc)
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=50) as pool:
        list(pool.map(lambda _: receive(), range(50)))

    assert errors == []
    assert len(numbers) == 50
    assert len(set(numbers)) == 50
    assert sorted(numbers) == [
        f"1405-09-{value:04d}" for value in range(1, 51)
    ]
    assert Sample.objects.count() == 50
