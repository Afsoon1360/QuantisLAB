"""The preview response shows raw structure only — no result, QC verdict or factor (T029).

The check walks the whole JSON payload, so a future field such as ``qc_status`` or
``corrected_value`` cannot be added without failing this test.
"""
from __future__ import annotations

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from tests.fixtures.synthetic_workbook import synthetic_xlsx_bytes

pytestmark = pytest.mark.django_db

UPLOAD_URL = "/api/imports/files"
CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

FORBIDDEN_KEYS = {
    "result",
    "results",
    "final_value",
    "reported_value",
    "corrected_value",
    "qc_status",
    "qc_evaluation",
    "qc_verdict",
    "correction",
    "correction_factor",
    "factor",
    "approved",
    "confidence",
    "is_approved",
}

REQUIRED_TOP_LEVEL = {
    "id",
    "original_filename",
    "sha256",
    "parse_status",
    "parser_version",
    "notice",
    "reading_count",
    "value_count",
    "value_state_counts",
    "element_counts",
    "pagination",
    "issues",
    "readings",
}

VALID_STATES = {
    "numeric",
    "zero",
    "negative",
    "text",
    "empty",
    "less_than",
    "greater_than",
    "parse_error",
}

NO_NUMBER_STATES = {"text", "empty", "parse_error"}


def _client() -> APIClient:
    user = get_user_model().objects.create_user("previewer", password="test-only-password")
    client = APIClient()
    client.force_authenticate(user)
    return client


def _upload_and_preview(tmp_path, settings) -> dict:
    settings.MEDIA_ROOT = tmp_path
    client = _client()
    upload = SimpleUploadedFile("synthetic.xlsx", synthetic_xlsx_bytes(), content_type=CONTENT_TYPE)
    created = client.post(UPLOAD_URL, {"file": upload}, format="multipart")
    assert created.status_code == 201, created.content

    response = client.get(f"{UPLOAD_URL}/{created.json()['id']}/preview")
    assert response.status_code == 200, response.content
    return response.json()


def _all_keys(node) -> set[str]:
    keys: set[str] = set()
    if isinstance(node, dict):
        for key, value in node.items():
            keys.add(key)
            keys |= _all_keys(value)
    elif isinstance(node, list):
        for item in node:
            keys |= _all_keys(item)
    return keys


def test_payload_has_the_structural_fields_and_no_result_field(tmp_path, settings):
    payload = _upload_and_preview(tmp_path, settings)

    assert REQUIRED_TOP_LEVEL <= set(payload)
    assert _all_keys(payload) & FORBIDDEN_KEYS == set()


def test_notice_states_the_raw_value_has_no_scientific_validity(tmp_path, settings):
    payload = _upload_and_preview(tmp_path, settings)

    assert "بدون اعتبار علمی" in payload["notice"]
    assert "QC" in payload["notice"]


def test_counts_and_pagination_describe_the_whole_file(tmp_path, settings):
    payload = _upload_and_preview(tmp_path, settings)

    assert payload["reading_count"] > 0
    assert payload["value_count"] == sum(payload["value_state_counts"].values())
    assert sum(payload["element_counts"].values()) == payload["value_count"]
    assert payload["pagination"]["total_readings"] == payload["reading_count"]
    assert len(payload["readings"]) <= payload["pagination"]["page_size"]


def test_every_value_keeps_element_wavelength_unit_and_cell(tmp_path, settings):
    payload = _upload_and_preview(tmp_path, settings)

    for reading in payload["readings"]:
        assert reading["sheet"]
        assert reading["row_number"] >= 1
        assert reading["values"], "a reading row always carries its measurement columns"
        for value in reading["values"]:
            assert value["element"]
            assert value["wavelength_nm"]
            assert value["unit"]
            assert value["active_header"]
            assert value["source_cell"]
            assert value["value_state"] in VALID_STATES


def test_non_numeric_states_never_carry_a_made_up_number(tmp_path, settings):
    payload = _upload_and_preview(tmp_path, settings)
    seen = set()

    for reading in payload["readings"]:
        for value in reading["values"]:
            seen.add(value["value_state"])
            if value["value_state"] in NO_NUMBER_STATES:
                assert value["numeric_value"] is None
            if value["value_state"] in {"less_than", "greater_than"}:
                assert value["numeric_value"] is not None
                assert value["raw_text"][0] in "<>"

    # The synthetic fixture contains at least one non-numeric state, so the loop ran.
    assert seen - {"numeric", "zero"}


def test_structural_issues_are_reported_without_a_verdict(tmp_path, settings):
    payload = _upload_and_preview(tmp_path, settings)

    for issue in payload["issues"]:
        assert issue["severity"] in {"info", "warning", "error"}
        assert issue["message"]
