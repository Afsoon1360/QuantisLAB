"""A12 (security part) — unsafe uploads are rejected before anything is written.

Covers a fake extension, non-XLSX content, an oversized payload, a ZIP-bomb-shaped
archive, error messages that must not leak a server path, and a corrupt workbook that
must keep the raw file but leave no half-parsed readings.
"""
from __future__ import annotations

import io
import zipfile

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.imports.models import RunReading, UploadedFile
from apps.imports.services.storage import MAX_UPLOAD_BYTES
from tests.fixtures.synthetic_workbook import synthetic_xlsx_bytes

pytestmark = pytest.mark.django_db

URL = "/api/imports/files"
CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _client() -> APIClient:
    user = get_user_model().objects.create_user("security", password="test-only-password")
    client = APIClient()
    client.force_authenticate(user)
    return client


def _post(data: bytes, *, filename: str = "run.xlsx", client: APIClient | None = None):
    upload = SimpleUploadedFile(filename, data, content_type=CONTENT_TYPE)
    return (client or _client()).post(URL, {"file": upload}, format="multipart")


def _stored_files(media_root) -> list:
    if not media_root.exists():
        return []
    return [path for path in media_root.rglob("*") if path.is_file()]


def test_executable_renamed_to_xlsx_is_rejected_without_writing(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path

    response = _post(b"MZ\x90\x00 not a workbook at all", filename="payload.xlsx")

    assert response.status_code == 400
    assert response.json()["code"] == "not_xlsx"
    assert UploadedFile.objects.count() == 0
    assert _stored_files(tmp_path) == []


def test_csv_content_with_xlsx_extension_is_rejected(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path

    response = _post(b"Sample Id,Al 396.153\ns1,5.1\n", filename="export.xlsx")

    assert response.status_code == 400
    assert response.json()["code"] == "not_xlsx"
    assert _stored_files(tmp_path) == []


def test_oversized_upload_is_rejected_before_writing(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    payload = b"PK\x03\x04" + b"0" * (MAX_UPLOAD_BYTES + 1)

    response = _post(payload, filename="huge.xlsx")

    assert response.status_code == 400
    assert response.json()["code"] == "file_too_large"
    assert UploadedFile.objects.count() == 0
    assert _stored_files(tmp_path) == []


def test_zip_bomb_is_rejected_before_extraction(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("xl/workbook.xml", b"0" * (5 * 1024 * 1024))

    response = _post(buffer.getvalue(), filename="bomb.xlsx")

    assert response.status_code == 400
    assert response.json()["code"] in {"suspicious_compression", "archive_too_large"}
    assert UploadedFile.objects.count() == 0
    assert _stored_files(tmp_path) == []


def test_error_messages_do_not_leak_server_paths(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path

    response = _post(b"not a workbook", filename="run.xlsx")
    payload = response.json()
    text = f"{payload.get('code', '')} {payload.get('detail', '')}"

    assert response.status_code == 400
    assert str(tmp_path) not in text
    assert "Traceback" not in text
    assert "C:\\" not in text
    assert "/" not in payload.get("detail", "")


def test_unreadable_workbook_keeps_the_raw_file_and_leaves_no_readings(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("docProps/core.xml", b"<broken")

    response = _post(buffer.getvalue(), filename="corrupt.xlsx")

    assert response.status_code == 422
    assert response.json()["code"] == "parse_failed"

    uploaded = UploadedFile.objects.get()
    assert uploaded.parse_status == UploadedFile.ParseStatus.FAILED
    assert RunReading.objects.filter(source_file=uploaded).count() == 0
    assert _stored_files(tmp_path) != []


def test_a_valid_workbook_is_still_accepted(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path

    response = _post(synthetic_xlsx_bytes())

    assert response.status_code == 201, response.content
    assert UploadedFile.objects.count() == 1
