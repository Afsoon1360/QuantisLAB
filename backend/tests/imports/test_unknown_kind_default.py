"""FR-001 / FR-005 — a row called ``blk`` stays "نامشخص"; the kind is never guessed."""
from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.imports.models import MappingEvent, RunReading, UploadedFile
from apps.imports.parser.constants import KIND_UNKNOWN, ROW_KINDS

from ..fixtures.raw_identifiers import stored_file
from ..fixtures.synthetic_workbook import synthetic_xlsx_bytes

CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

pytestmark = pytest.mark.django_db


def _client() -> APIClient:
    user = get_user_model().objects.create_user("kindexpert", password="test-only-password")
    client = APIClient()
    client.force_authenticate(user)
    return client


def test_blank_like_name_is_not_classified_as_blank():
    uploaded = stored_file(raw_ids=("blk",))

    reading = RunReading.objects.filter(source_file=uploaded, raw_sample_id="blk").first()

    assert reading.kind == KIND_UNKNOWN
    assert reading.kind != "blank"


def test_parsed_workbook_rows_default_to_unknown_and_say_so(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    upload = SimpleUploadedFile("synthetic.xlsx", synthetic_xlsx_bytes(), content_type=CONTENT_TYPE)

    created = _client().post("/api/imports/files", {"file": upload}, format="multipart")
    assert created.status_code == 201, created.content

    uploaded = UploadedFile.objects.get(pk=created.json()["id"])
    kinds = set(RunReading.objects.filter(source_file=uploaded).values_list("kind", flat=True))
    assert kinds == {KIND_UNKNOWN}

    kind_issues = uploaded.issues.filter(code="row_kind_unknown")
    assert kind_issues.exists()
    assert set(kind_issues.values_list("severity", flat=True)) == {"info"}


def test_expert_can_set_the_kind_and_the_decision_is_recorded():
    uploaded = stored_file(raw_ids=("s1",))
    reading = RunReading.objects.filter(source_file=uploaded, raw_sample_id="s1").first()

    response = _client().patch(
        f"/api/imports/files/{uploaded.id}/readings/{reading.id}/kind",
        {"kind": "crm_lcs", "reason": "شناسه در لیست CRM"},
        format="json",
    )

    assert response.status_code == 200, response.content
    assert response.json()["kind"] == "crm_lcs"
    reading.refresh_from_db()
    assert reading.kind == "crm_lcs"

    event = MappingEvent.objects.get(reading=reading)
    assert event.target == MappingEvent.TARGET_ROW_KIND
    assert (event.previous_value, event.new_value) == (KIND_UNKNOWN, "crm_lcs")
    assert event.actor is not None


def test_unknown_kind_value_is_refused():
    uploaded = stored_file(raw_ids=("s1",))
    reading = RunReading.objects.filter(source_file=uploaded, raw_sample_id="s1").first()

    response = _client().patch(
        f"/api/imports/files/{uploaded.id}/readings/{reading.id}/kind",
        {"kind": "probably_blank"},
        format="json",
    )

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_kind"
    reading.refresh_from_db()
    assert reading.kind == KIND_UNKNOWN
    assert MappingEvent.objects.count() == 0


def test_reading_from_another_file_cannot_be_changed():
    first = stored_file(raw_ids=("s1",))
    second = stored_file(raw_ids=("s2",), filename="second.xlsx")
    reading = RunReading.objects.filter(source_file=first, raw_sample_id="s1").first()

    response = _client().patch(
        f"/api/imports/files/{second.id}/readings/{reading.id}/kind",
        {"kind": "sample"},
        format="json",
    )

    assert response.status_code == 404
    assert response.json()["code"] == "reading_not_found"


def test_every_named_kind_is_accepted():
    uploaded = stored_file(raw_ids=("s1",))
    reading = RunReading.objects.filter(source_file=uploaded, raw_sample_id="s1").first()
    client = _client()

    for kind in ROW_KINDS:
        response = client.patch(
            f"/api/imports/files/{uploaded.id}/readings/{reading.id}/kind",
            {"kind": kind},
            format="json",
        )
        assert response.status_code == 200, (kind, response.content)
        assert response.json()["kind"] == kind
