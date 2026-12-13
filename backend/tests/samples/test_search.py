"""Search and case view (017 US3): acceptance code, raw id, project, status counts."""
from __future__ import annotations

import pytest

from apps.imports.models import Sample as ImportSample
from apps.imports.models import SampleIdMapping, UploadedFile
from apps.samples.models import Case
from apps.samples.services import transition_status
from tests.accounts.helpers import auth_client, make_user
from tests.samples.helpers import make_case, make_project, make_sample

pytestmark = pytest.mark.django_db


def _mapping(*, raw_text: str, code: str, approved: bool) -> SampleIdMapping:
    uploaded = UploadedFile.objects.create(
        original_filename="synthetic-track.xlsx",
        sha256="d" * 64,
        storage_path="instrument-uploads/2026/12/d.xlsx",
        size_bytes=1,
    )
    target = ImportSample.objects.create(code=code)
    return SampleIdMapping.objects.create(
        source_file=uploaded,
        raw_text=raw_text,
        sample=target,
        status=(
            SampleIdMapping.Status.APPROVED
            if approved
            else SampleIdMapping.Status.DRAFT
        ),
    )


def test_an_acceptance_code_gives_one_exact_result():
    project = make_project()
    target = make_sample(project=project)
    make_sample(project=project)
    operator = make_user("search-op", role="operator")

    response = auth_client(operator).get(
        f"/api/samples/samples/search/?q={target.reception_number}"
    )

    body = response.json()
    assert response.status_code == 200
    assert body["count"] == 1
    assert body["results"][0]["id"] == target.pk


def test_a_project_title_finds_its_samples():
    project = make_project(code="SYN-PRJ-9", name="پروژهٔ جست‌وجو")
    make_sample(project=project)
    operator = make_user("search-op2", role="operator")

    body = auth_client(operator).get("/api/samples/samples/search/?q=جست‌وجو").json()

    assert body["count"] == 1
    assert body["results"][0]["project_code"] == "SYN-PRJ-9"


def test_an_unconfirmed_raw_id_is_labelled_in_the_result():
    project = make_project()
    sample = make_sample(project=project, client_reference="SYN-RAW-77")
    _mapping(raw_text="SYN-RAW-77", code="SYN-RAW-77", approved=False)
    operator = make_user("search-op3", role="operator")

    body = auth_client(operator).get("/api/samples/samples/search/?q=SYN-RAW-77").json()

    assert body["count"] == 1
    row = body["results"][0]
    assert row["id"] == sample.pk
    assert row["mapping_status"] == "draft"
    assert row["mapping_label"] == "نگاشت تأییدنشده"
    assert row["matched_raw_ids"] == ["SYN-RAW-77"]


def test_an_empty_query_returns_nothing():
    operator = make_user("search-op4", role="operator")

    body = auth_client(operator).get("/api/samples/samples/search/?q=").json()

    assert body["count"] == 0


def test_the_case_view_counts_every_status():
    project = make_project()
    case = make_case(project)
    first = make_sample(project=project)
    second = make_sample(project=project)
    for sample in (first, second):
        sample.case = case
        sample.save(update_fields=["case"])
    transition_status(actor=None, sample=second, to_status="queued")
    operator = make_user("search-op5", role="operator")

    body = auth_client(operator).get(f"/api/samples/cases/{case.pk}/").json()

    assert body["count"] == 2
    assert body["status_counts"]["accepted"] == 1
    assert body["status_counts"]["queued"] == 1
    assert {row["id"] for row in body["samples"]} == {first.pk, second.pk}


def test_a_sample_without_a_case_gets_a_simple_case():
    project = make_project()
    sample = make_sample(project=project)
    operator = make_user("search-op6", role="operator")

    body = auth_client(operator).get(f"/api/samples/samples/{sample.pk}/case/").json()

    sample.refresh_from_db()
    assert sample.case_id is not None
    assert body["case"]["code"] == f"AUTO-{sample.reception_number}"
    assert Case.objects.filter(project=project).count() == 1
    assert sample.events.filter(action="case_changed").exists()
