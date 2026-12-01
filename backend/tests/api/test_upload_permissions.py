"""FR-012 — upload and preview are closed to anonymous requests (T013)."""
from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.imports.models import UploadedFile

pytestmark = pytest.mark.django_db

UPLOAD_URL = "/api/imports/files"
CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _stored_file() -> UploadedFile:
    return UploadedFile.objects.create(
        original_filename="synthetic.xlsx",
        sha256="c" * 64,
        storage_path="instrument-uploads/2026/11/c.xlsx",
        size_bytes=10,
        parse_status=UploadedFile.ParseStatus.PARSED,
    )


def test_anonymous_upload_is_rejected():
    upload = SimpleUploadedFile("run.xlsx", b"PK\x03\x04", content_type=CONTENT_TYPE)

    response = APIClient().post(UPLOAD_URL, {"file": upload}, format="multipart")

    assert response.status_code in {401, 403}
    assert UploadedFile.objects.count() == 0


def test_anonymous_preview_is_rejected():
    stored = _stored_file()

    response = APIClient().get(f"/api/imports/files/{stored.id}/preview")

    assert response.status_code in {401, 403}


def test_authenticated_preview_of_an_unknown_file_is_404():
    user = get_user_model().objects.create_user("viewer", password="test-only-password")
    client = APIClient()
    client.force_authenticate(user)

    response = client.get("/api/imports/files/999999/preview")

    assert response.status_code == 404
    assert response.json()["code"] == "not_found"


def test_authenticated_preview_of_an_existing_file_is_allowed():
    stored = _stored_file()
    user = get_user_model().objects.create_user("reader", password="test-only-password")
    client = APIClient()
    client.force_authenticate(user)

    response = client.get(f"/api/imports/files/{stored.id}/preview")

    assert response.status_code == 200, response.content
