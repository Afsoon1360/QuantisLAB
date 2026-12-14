"""023 — a device or a format without a tested importer never accepts an upload."""
from __future__ import annotations

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.imports.models import UploadedFile
from apps.labconfig.models import Instrument
from tests.accounts.helpers import auth_client, make_user
from tests.fixtures.synthetic_workbook import synthetic_xlsx_bytes

pytestmark = pytest.mark.django_db

UPLOAD_URL = "/api/imports/files"
CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _upload(name: str = "synthetic-profile.xlsx") -> SimpleUploadedFile:
    return SimpleUploadedFile(name, synthetic_xlsx_bytes(), content_type=CONTENT_TYPE)


def test_default_upload_records_the_profile_and_version(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    user = make_user("profile-op", role="operator")

    response = auth_client(user).post(UPLOAD_URL, {"file": _upload()}, format="multipart")

    assert response.status_code == 201, response.content
    body = response.json()
    assert body["parser_profile"] == "icp_oes"
    stored = UploadedFile.objects.get()
    assert stored.parser_profile == "icp_oes"
    assert stored.parser_version


def test_device_without_a_tested_importer_is_blocked(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    user = make_user("profile-op2", role="operator")
    instrument = Instrument.objects.create(
        name="SYN-INSTRUMENT-2", model="SYN-MODEL-2", has_tested_importer=False
    )

    response = auth_client(user).post(
        UPLOAD_URL,
        {"file": _upload("synthetic-instrument-2.xlsx"), "instrument": instrument.pk},
        format="multipart",
    )

    assert response.status_code == 409
    assert response.json()["code"] == "instrument_not_ready"
    assert UploadedFile.objects.count() == 0


def test_device_with_a_tested_importer_is_accepted(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    user = make_user("profile-op3", role="operator")
    instrument = Instrument.objects.create(
        name="SYN-INSTRUMENT-1", model="SYN-MODEL-1", has_tested_importer=True
    )

    response = auth_client(user).post(
        UPLOAD_URL,
        {"file": _upload("synthetic-instrument-1.xlsx"), "instrument": instrument.pk},
        format="multipart",
    )

    assert response.status_code == 201, response.content


def test_unknown_profile_name_is_blocked(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    user = make_user("profile-op4", role="operator")

    response = auth_client(user).post(
        UPLOAD_URL,
        {"file": _upload("synthetic-second.xlsx"), "parser_profile": "second_instrument"},
        format="multipart",
    )

    assert response.status_code == 409
    assert response.json()["code"] == "profile_not_tested"
    assert UploadedFile.objects.count() == 0
