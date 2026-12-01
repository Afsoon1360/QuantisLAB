"""Preview counts and pages over the whole file, not over the first page.

The file is materialised directly through the ORM: the parser itself is covered by
the 001 tests, and this test is about how the preview endpoint queries the data.
"""
from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.imports.models import MeasuredValue, RunReading, UploadedFile

pytestmark = pytest.mark.django_db

READINGS = 600
VALUES_PER_READING = 2


def _client() -> APIClient:
    user = get_user_model().objects.create_user("viewer", password="test-only-password")
    client = APIClient()
    client.force_authenticate(user)
    return client


def _stored_file() -> UploadedFile:
    uploaded = UploadedFile.objects.create(
        original_filename="synthetic-large.xlsx",
        sha256="b" * 64,
        storage_path="instrument-uploads/2026/11/b.xlsx",
        size_bytes=10,
        parse_status=UploadedFile.ParseStatus.PARSED,
    )
    readings = [
        RunReading(
            source_file=uploaded,
            sheet="Corrected Intensities",
            row_number=index,
            sequence_no=index,
            raw_sample_id=f"s{index}",
        )
        for index in range(1, READINGS + 1)
    ]
    created = RunReading.objects.bulk_create(readings)

    values = []
    for reading in created:
        for offset in range(VALUES_PER_READING):
            values.append(
                MeasuredValue(
                    reading=reading,
                    element="Al" if offset == 0 else "Fe",
                    wavelength_nm=None,
                    unit="wt%",
                    active_header="synthetic header",
                    raw_text="1.0",
                    numeric_value="1.0",
                    value_state="numeric" if offset == 0 else "less_than",
                    source_sheet="Corrected Intensities",
                    source_row=reading.row_number,
                    source_column=offset + 2,
                    source_cell=f"{'BC'[offset]}{reading.row_number}",
                )
            )
    MeasuredValue.objects.bulk_create(values)
    return uploaded


def test_counts_cover_the_whole_file_and_page_holds_only_page_size():
    uploaded = _stored_file()
    response = _client().get(f"/api/imports/files/{uploaded.id}/preview?page_size=100")

    assert response.status_code == 200, response.content
    payload = response.json()

    assert payload["reading_count"] == READINGS
    assert payload["value_count"] == READINGS * VALUES_PER_READING
    assert sum(payload["value_state_counts"].values()) == READINGS * VALUES_PER_READING
    assert sum(payload["element_counts"].values()) == READINGS * VALUES_PER_READING
    assert payload["value_state_counts"] == {"numeric": READINGS, "less_than": READINGS}
    assert len(payload["readings"]) == 100
    assert payload["pagination"] == {
        "page": 1,
        "page_size": 100,
        "total_readings": READINGS,
        "total_pages": 6,
        "has_next": True,
        "has_previous": False,
    }


def test_second_page_does_not_overlap_the_first():
    uploaded = _stored_file()
    client = _client()

    first = client.get(f"/api/imports/files/{uploaded.id}/preview?page=1&page_size=100").json()
    second = client.get(f"/api/imports/files/{uploaded.id}/preview?page=2&page_size=100").json()

    first_ids = {row["id"] for row in first["readings"]}
    second_ids = {row["id"] for row in second["readings"]}

    assert second["pagination"]["page"] == 2
    assert len(second["readings"]) == 100
    assert first_ids.isdisjoint(second_ids)


def test_page_outside_range_returns_404_with_counts():
    uploaded = _stored_file()
    response = _client().get(f"/api/imports/files/{uploaded.id}/preview?page=99&page_size=100")

    assert response.status_code == 404
    payload = response.json()
    assert payload["code"] == "page_out_of_range"
    assert payload["total_readings"] == READINGS


def test_page_size_is_clamped_to_the_maximum():
    uploaded = _stored_file()
    payload = _client().get(f"/api/imports/files/{uploaded.id}/preview?page_size=10000").json()

    assert payload["pagination"]["page_size"] == 500
    assert len(payload["readings"]) == 500
