"""026 — the five remaining management dashboards read only stored rows."""
from __future__ import annotations

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.imports.models import MeasuredValue, SampleIdMapping
from apps.reporting.models import ReportVersion, ResultSet
from apps.labconfig.models import InstrumentRun
from apps.samples.models import Sample as ReceptionSample
from tests.accounts.helpers import make_user
from tests.dashboard.fixtures import failed_file, file_with_unmapped_id
from tests.fixtures.engine_data import add_value, make_file
from tests.labconfig.helpers import make_instrument, make_test_type
from tests.samples.helpers import make_sample

pytestmark = pytest.mark.django_db


def _client(user=None) -> APIClient:
    client = APIClient()
    if user is None:
        import uuid

        user = make_user(f"ops-dash-{uuid.uuid4().hex[:8]}", role="technical_manager")
    client.force_authenticate(user=user)
    return client


def test_reception_dashboard_counts_today_month_and_origin():
    project = make_sample().project
    external = make_sample(project=project)
    external.origin = ReceptionSample.Origin.EXTERNAL
    external.save(update_fields=["origin"])

    body = _client().get("/api/dashboard/reception/").json()

    assert body["counts"]["month"] == 2
    assert body["counts"]["today"] == 2
    assert body["counts"]["internal"] == 1
    assert body["counts"]["external"] == 1
    assert len(body["items"]) == 2
    assert all(card["href"] for card in body["cards"])


def test_management_dashboard_has_no_average_when_no_report_pair_exists():
    make_sample()
    body = _client().get("/api/dashboard/management/").json()

    assert body["counts"]["month_in"] == 1
    assert body["counts"]["month_out"] == 0
    assert body["counts"]["avg_days_to_report"] is None
    average_card = next(c for c in body["cards"] if c["key"] == "avg_days_to_report")
    assert average_card["value"] == "نامشخص"


def test_instrument_dashboard_counts_runs_files_readings_and_qc():
    instrument = make_instrument(name="SYN-ICP", model="SYN-MODEL")
    test_type = make_test_type("SYN-TT")
    run = InstrumentRun.objects.create(
        instrument=instrument,
        test_type=test_type,
        run_at=timezone.now(),
    )
    uploaded = make_file(name="synthetic-ops-instrument.xlsx", sha="c" * 64)
    uploaded.run = run
    uploaded.save(update_fields=["run"])
    add_value(uploaded, raw="5.00", row=2)
    from tests.fixtures.engine_data import accepted_qc

    accepted_qc(uploaded, element="Cu")

    body = _client().get("/api/dashboard/instruments/").json()

    assert body["counts"]["instruments"] == 1
    assert body["counts"]["runs"] == 1
    assert body["counts"]["files"] == 1
    assert len(body["items"]) == 1
    assert "QC قبول: 1" in body["items"][0]["meta"]
    assert "قرائت: 1" in body["items"][0]["subtitle"]


def test_reports_dashboard_counts_versions_and_bottlenecks():
    uploaded = make_file(name="synthetic-ops-report.xlsx", sha="d" * 64)
    result_set = ResultSet.objects.create(source_file=uploaded, label="synthetic set")
    ReportVersion.objects.create(
        result_set=result_set,
        report_number="SYN-RPT-1",
        revision=1,
        kind=ReportVersion.Kind.CUSTOMER,
        status=ReportVersion.Status.PUBLISHED,
    )
    ReportVersion.objects.create(
        result_set=result_set,
        report_number="SYN-RPT-1",
        revision=2,
        kind=ReportVersion.Kind.CUSTOMER,
        status=ReportVersion.Status.DRAFT,
    )
    file_with_unmapped_id("dashops")

    counts = _client().get("/api/dashboard/reports/").json()["counts"]

    assert counts["published"] == 1
    assert counts["drafts"] == 1
    assert counts["amendments"] == 1
    assert counts["downloads"] == 0
    assert counts["unmapped_files"] == 1


def test_data_quality_dashboard_reports_zero_counts_and_unknown_rate_without_data():
    counts = _client().get("/api/dashboard/data-quality/").json()["counts"]

    assert counts["files"] == 0
    assert counts["duplicates"] == 0
    assert counts["parse_failed"] == 0
    assert counts["mapping_success_rate"] is None
    cards = {c["key"]: c for c in _client().get("/api/dashboard/data-quality/").json()["cards"]}
    assert cards["mapping_rate"]["value"] == "نامشخص"


def test_data_quality_dashboard_counts_states_mappings_and_manual_changes():
    uploaded = make_file(name="synthetic-ops-dq.xlsx", sha="e" * 64)
    _reading, measured = add_value(uploaded, raw="5.00", row=2)
    MeasuredValue.objects.filter(pk=measured.pk).update(value_state="text")
    failed_file("dashdq")
    duplicate = make_file(name="synthetic-ops-dup.xlsx", sha="f" * 64)
    duplicate.duplicate_of = uploaded
    duplicate.save(update_fields=["duplicate_of"])
    from apps.imports.models import Sample as ImportSample

    target = ImportSample.objects.create(code="SYN-DQ-1")
    SampleIdMapping.objects.create(
        source_file=uploaded,
        raw_text=measured.reading.raw_sample_id,
        sample=target,
        status=SampleIdMapping.Status.APPROVED,
    )
    body = _client().get("/api/dashboard/data-quality/").json()

    counts = body["counts"]
    assert counts["duplicates"] == 1
    assert counts["parse_failed"] == 1
    assert counts["non_numeric"] == 1
    assert counts["mapping_approved"] == 1
    assert counts["mapping_success_rate"] == "100.0"
    assert any(item["title"] == "متن" for item in body["items"])


def test_dashboards_require_a_role():
    response = APIClient().get("/api/dashboard/reception/")
    assert response.status_code in {401, 403}

    operator = make_user("ops-dash-op", role="operator")
    assert _client(operator).get("/api/dashboard/management/").status_code == 200
    roleless = make_user("ops-dash-none", role=None)
    assert _client(roleless).get("/api/dashboard/reports/").status_code == 403
