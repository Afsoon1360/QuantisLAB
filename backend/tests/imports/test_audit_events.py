"""Every upload and every preview leaves one append-only audit row (spec 000 FR-007/008)."""
from __future__ import annotations

import io
import zipfile

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.imports.models import AuditEvent, UploadedFile

from ..fixtures.synthetic_workbook import synthetic_xlsx_bytes

pytestmark = pytest.mark.django_db

CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
URL = "/api/imports/files"


def _client() -> tuple[APIClient, object]:
    user = get_user_model().objects.create_user("auditor", password="test-only-password")
    client = APIClient()
    client.force_authenticate(user)
    return client, user


def _upload(client: APIClient, data: bytes | None = None):
    payload = data if data is not None else synthetic_xlsx_bytes()
    upload = SimpleUploadedFile("run.xlsx", payload, content_type=CONTENT_TYPE)
    return client.post(URL, {"file": upload}, format="multipart")


def test_upload_records_who_uploaded_which_file(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    client, user = _client()

    response = _upload(client)

    assert response.status_code == 201, response.content
    event = AuditEvent.objects.get(action=AuditEvent.Action.FILE_UPLOADED)
    assert event.actor == user
    assert event.source_file_id == response.json()["id"]
    assert event.file_sha256 == response.json()["sha256"]
    assert len(event.file_sha256) == 64
    assert event.details["outcome"] == "parsed"


def test_preview_records_a_view_without_touching_the_upload_event(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    client, user = _client()
    uploaded_id = _upload(client).json()["id"]
    upload_event = AuditEvent.objects.get(action=AuditEvent.Action.FILE_UPLOADED)

    response = client.get(f"/api/imports/files/{uploaded_id}/preview?page_size=10")

    assert response.status_code == 200, response.content
    assert AuditEvent.objects.filter(action=AuditEvent.Action.FILE_UPLOADED).count() == 1
    view_event = AuditEvent.objects.get(action=AuditEvent.Action.FILE_VIEWED)
    assert view_event.actor == user
    assert view_event.source_file_id == uploaded_id
    assert view_event.details == {"page": 1, "page_size": 10}
    upload_event.refresh_from_db()
    assert upload_event.details["outcome"] == "parsed"


def test_rejected_duplicate_does_not_create_a_second_upload_event(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    client, _ = _client()
    data = synthetic_xlsx_bytes()

    assert _upload(client, data).status_code == 201
    assert _upload(client, data).status_code == 409

    assert AuditEvent.objects.filter(action=AuditEvent.Action.FILE_UPLOADED).count() == 1


def _unreadable_but_plausible_xlsx() -> bytes:
    """A real ZIP with an XML part, so upload validation passes and parsing fails."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("docProps/core.xml", "<coreProperties/>")
    return buffer.getvalue()


def test_failed_parse_is_audited_with_its_outcome(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    client, _ = _client()
    broken = _unreadable_but_plausible_xlsx()

    response = _upload(client, broken)

    assert response.status_code == 422
    event = AuditEvent.objects.get(action=AuditEvent.Action.FILE_UPLOADED)
    assert event.details["outcome"] == "parse_failed"
    assert UploadedFile.objects.filter(pk=event.source_file_id).exists()
