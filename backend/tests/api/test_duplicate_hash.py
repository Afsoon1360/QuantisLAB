"""A12 — uploading the same bytes twice warns and never silently creates a second record.

These tests need the development/test database and therefore cannot run while the
runtime secrets file is unreadable to the executing account.
"""
from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.imports.models import UploadedFile
from tests.fixtures.synthetic_workbook import synthetic_xlsx_bytes

pytestmark = pytest.mark.django_db

URL = "/api/imports/files"
CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _authenticated_client() -> APIClient:
    user = get_user_model().objects.create_user("tester", password="test-only-password")
    client = APIClient()
    client.force_authenticate(user)
    return client


def _upload(client: APIClient, data: bytes, *, filename: str = "run.xlsx", extra: dict | None = None):
    upload = SimpleUploadedFile(filename, data, content_type=CONTENT_TYPE)
    return client.post(URL, {"file": upload, **(extra or {})}, format="multipart")


def test_first_upload_is_stored_and_parsed(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    response = _upload(_authenticated_client(), synthetic_xlsx_bytes())

    assert response.status_code == 201, response.content
    payload = response.json()
    # The synthetic file carries raw sample ids, so it stops at NEEDS_MAPPING until an
    # expert approves every identifier mapping (002 FR-003).
    assert payload["parse_status"] == UploadedFile.ParseStatus.NEEDS_MAPPING
    assert payload["reading_count"] > 0
    assert len(payload["sha256"]) == 64


def test_same_bytes_with_another_name_are_rejected(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    client = _authenticated_client()
    data = synthetic_xlsx_bytes()

    assert _upload(client, data, filename="first.xlsx").status_code == 201
    second = _upload(client, data, filename="renamed.xlsx")

    assert second.status_code == 409
    assert second.json()["code"] == "duplicate_file"
    assert UploadedFile.objects.count() == 1


def test_explicit_confirmation_creates_a_linked_duplicate(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    client = _authenticated_client()
    data = synthetic_xlsx_bytes()

    first = _upload(client, data)
    confirmed = _upload(client, data, extra={"confirm_duplicate": "true"})

    assert first.status_code == 201
    assert confirmed.status_code == 201
    assert confirmed.json()["duplicate_of"] == first.json()["id"]
    assert UploadedFile.objects.count() == 2


def test_non_xlsx_upload_is_rejected(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    response = _upload(_authenticated_client(), b"not a workbook")

    assert response.status_code == 400
    assert response.json()["code"] == "not_xlsx"
    assert UploadedFile.objects.count() == 0


def test_anonymous_upload_is_rejected(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    response = _upload(APIClient(), synthetic_xlsx_bytes())

    assert response.status_code in {401, 403}
    assert UploadedFile.objects.count() == 0
