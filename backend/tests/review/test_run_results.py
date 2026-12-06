"""013 US1/US2 — per-element verdicts, raw text and stored trace on the review table."""
from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from apps.engine.models import CalculationTrace
from tests.accounts.helpers import auth_client, make_user
from tests.fixtures.review_data import make_review_run

pytestmark = pytest.mark.django_db


def _rows(payload: dict) -> dict[str, dict]:
    return {row["element"]: row for row in payload["results"]}


def test_each_element_keeps_its_own_verdict():
    data = make_review_run()
    rows = _rows(auth_client(make_user("rev-op")).get(data.url).json())

    assert rows["Cu"]["status"] == "ok"
    assert rows["Zn"]["status"] == "needs_review"
    assert rows["Cd"]["status"] == "retest_or_dilution_required"
    # A single run verdict would hide exactly the difference the reviewer must see.
    assert len({rows[e]["status"] for e in ("Cu", "Zn", "Cd")}) == 3


def test_less_than_value_keeps_its_original_text():
    data = make_review_run()
    row = _rows(auth_client(make_user("rev-op2")).get(data.url).json())["Pb"]

    assert row["raw_text"] == "<0.01"
    assert row["value_state"] == "less_than"
    assert row["raw_value"] is None
    assert row["official_value"] is None


def test_needs_review_filter_keeps_only_open_rows():
    data = make_review_run()
    payload = auth_client(make_user("rev-op3")).get(
        f"{data.url}?filter=needs_review"
    ).json()

    elements = {row["element"] for row in payload["results"]}
    assert elements == {"Zn", "Pb", "Cd"}
    assert payload["count"] == 4
    assert payload["filtered_count"] == 3


def test_trace_matches_the_stored_steps_without_recalculation():
    data = make_review_run()
    row = _rows(auth_client(make_user("rev-op4")).get(data.url).json())["Cu"]

    stored = [
        {
            "step_no": step.step_no,
            "label": step.label,
            "input_value": str(step.input_value) if step.input_value is not None else None,
            "output_value": str(step.output_value) if step.output_value is not None else None,
            "detail": step.detail,
        }
        for step in CalculationTrace.objects.filter(result=data.accepted).order_by("step_no")
    ]

    assert row["trace"] == stored
    assert row["trace"][0]["detail"]["source_cell"] == "C2"
    assert row["source"]["file"] == data.source_file.pk
    assert row["source"]["sheet"] == "Conc. in Sample Units"
    assert row["method"]["method_code"] == data.method.method_code


def test_element_and_sample_filters_are_applied():
    data = make_review_run()
    client = auth_client(make_user("rev-op5"))

    by_element = client.get(f"{data.url}?element=Zn").json()
    by_sample = client.get(f"{data.url}?sample=synthetic-3").json()

    assert [row["element"] for row in by_element["results"]] == ["Zn"]
    assert [row["element"] for row in by_sample["results"]] == ["Cd"]


def test_unknown_run_answers_404():
    response = auth_client(make_user("rev-op6")).get("/api/reporting/runs/999999/results/")

    assert response.status_code == 404


def test_anonymous_read_is_refused():
    data = make_review_run()

    assert APIClient().get(data.url).status_code == 401
