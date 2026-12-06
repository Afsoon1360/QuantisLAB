"""013 FR-006 — the retest row only points at plan 016, no parallel cycle is built."""
from __future__ import annotations

import pytest
from django.urls import Resolver404, resolve

from tests.accounts.helpers import auth_client, make_user
from tests.fixtures.review_data import make_review_run

pytestmark = pytest.mark.django_db


def _rows(data) -> dict[str, dict]:
    payload = auth_client(make_user("rev-retest")).get(data.url).json()
    return {row["element"]: row for row in payload["results"]}


def test_retest_row_marks_the_cycle_as_not_available_yet():
    data = make_review_run()
    row = _rows(data)["Cd"]

    assert row["retest"]["required"] is True
    assert row["retest"]["available"] is False
    assert row["retest"]["plan"] == "016-dilution-and-retest-cycle"


def test_other_rows_do_not_ask_for_a_retest():
    data = make_review_run()
    row = _rows(data)["Cu"]

    assert row["retest"]["required"] is False


def test_no_dilution_route_is_created_in_this_plan():
    with pytest.raises(Resolver404):
        resolve("/api/reporting/retest-requests/")
