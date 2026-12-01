"""Structural file list, sheet report and status chain for the preview UI (003 T007/T016).

These checks also pin the red line of this slice: the list and the history describe the
file, and no payload gains a result, QC verdict or correction field.
"""
from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from tests.fixtures.synthetic_workbook import synthetic_xlsx_bytes

pytestmark = pytest.mark.django_db

FILES_URL = "/api/imports/files"
CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

EXPECTED_SHEETS = 9

RESULT_KEYS = {
    "result",
    "results",
    "final_value",
    "reported_value",
    "corrected_value",
    "qc_status",
    "correction_factor",
    "confidence",
}


def _client(username: str = "viewer") -> APIClient:
    user = get_user_model().objects.create_user(username, password="test-only-password")
    client = APIClient()
    client.force_authenticate(user)
    return client


def _upload(client: APIClient) -> dict:
    upload = SimpleUploadedFile("synthetic.xlsx", synthetic_xlsx_bytes(), content_type=CONTENT_TYPE)
    created = client.post(FILES_URL, {"file": upload}, format="multipart")
    assert created.status_code == 201, created.content
    return created.json()


def test_anonymous_list_and_history_are_rejected():
    client = APIClient()

    assert client.get(FILES_URL).status_code in {401, 403}
    assert client.get(f"{FILES_URL}/1/status-history").status_code in {401, 403}


def test_list_reports_the_same_structural_counts_as_the_preview(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    client = _client()
    created = _upload(client)

    listed = client.get(FILES_URL)
    assert listed.status_code == 200, listed.content
    payload = listed.json()
    assert payload["count"] == 1
    entry = payload["files"][0]

    preview = client.get(f"{FILES_URL}/{created['id']}/preview").json()
    assert entry["id"] == created["id"]
    assert entry["reading_count"] == preview["reading_count"]
    assert entry["value_count"] == preview["value_count"]
    assert entry["issue_count"] == len(preview["issues"])
    assert entry["parse_status"] == preview["parse_status"]
    assert entry["parse_status_label"]
    assert set(payload["files"][0]) & RESULT_KEYS == set()


def test_preview_lists_all_nine_expected_sheets_with_their_status(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    client = _client()
    created = _upload(client)

    preview = client.get(f"{FILES_URL}/{created['id']}/preview").json()

    assert len(preview["sheets"]) == EXPECTED_SHEETS
    statuses = {sheet["name"]: sheet["status"] for sheet in preview["sheets"]}
    assert set(statuses.values()) <= {"populated", "empty", "missing"}
    # The synthetic workbook contains every expected sheet, some of them empty.
    assert "populated" in statuses.values()
    assert "empty" in statuses.values()


def test_status_history_is_ordered_and_records_actor_and_reason(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    client = _client("auditor")
    created = _upload(client)

    response = client.get(f"{FILES_URL}/{created['id']}/status-history")

    assert response.status_code == 200, response.content
    payload = response.json()
    transitions = payload["transitions"]
    assert [item["to_status"] for item in transitions] == [
        "FILE_UPLOADED",
        payload["parse_status"],
    ]
    assert transitions[0]["from_status"] == ""
    assert transitions[0]["actor"] == "auditor"
    assert transitions[0]["reason"] == "file_uploaded"
    assert transitions[1]["reason"] == "structure_parsed"
    assert all(item["at"] for item in transitions)
    assert all(item["to_label"] for item in transitions)
    assert set(payload) & RESULT_KEYS == set()


def test_status_history_of_an_unknown_file_is_a_clean_404():
    response = _client().get(f"{FILES_URL}/999999/status-history")

    assert response.status_code == 404
    assert response.json()["code"] == "not_found"
