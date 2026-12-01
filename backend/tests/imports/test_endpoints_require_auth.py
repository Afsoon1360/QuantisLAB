"""Both import endpoints must reject anonymous callers (constitution §10)."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.imports.models import AuditEvent, UploadedFile

from ..fixtures.synthetic_workbook import synthetic_xlsx_bytes

pytestmark = pytest.mark.django_db

CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _upload(client: APIClient):
    upload = SimpleUploadedFile("anon.xlsx", synthetic_xlsx_bytes(), content_type=CONTENT_TYPE)
    return client.post("/api/imports/files", {"file": upload}, format="multipart")


def _stored_file() -> UploadedFile:
    return UploadedFile.objects.create(
        original_filename="synthetic.xlsx",
        sha256="c" * 64,
        storage_path="instrument-uploads/2026/11/c.xlsx",
        size_bytes=1,
    )


def test_anonymous_upload_is_rejected_and_stores_nothing(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path

    response = _upload(APIClient())

    assert response.status_code in {401, 403}
    assert UploadedFile.objects.count() == 0
    assert AuditEvent.objects.count() == 0


def test_anonymous_preview_is_rejected_and_audits_nothing():
    stored = _stored_file()

    response = APIClient().get(f"/api/imports/files/{stored.id}/preview")

    assert response.status_code in {401, 403}
    assert AuditEvent.objects.count() == 0
