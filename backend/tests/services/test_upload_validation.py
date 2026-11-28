"""Upload validation: non-XLSX payloads and empty files are rejected before any write."""
from __future__ import annotations

import io
import zipfile

import pytest

from apps.imports.services.storage import (
    MAX_UPLOAD_BYTES,
    UploadRejected,
    safe_original_name,
    sha256_bytes,
    validate_xlsx_bytes,
)
from tests.fixtures.synthetic_workbook import synthetic_xlsx_bytes


def test_valid_synthetic_workbook_is_accepted():
    data = synthetic_xlsx_bytes()
    validate_xlsx_bytes(data)


def test_empty_payload_is_rejected():
    with pytest.raises(UploadRejected) as error:
        validate_xlsx_bytes(b"")
    assert error.value.code == "empty_file"


def test_plain_text_renamed_to_xlsx_is_rejected():
    with pytest.raises(UploadRejected) as error:
        validate_xlsx_bytes(b"Sample Id,Al\ns1,5.1\n")
    assert error.value.code == "not_xlsx"


def test_oversized_payload_is_rejected():
    payload = b"PK\x03\x04" + b"0" * (MAX_UPLOAD_BYTES + 1)
    with pytest.raises(UploadRejected) as error:
        validate_xlsx_bytes(payload)
    assert error.value.code == "file_too_large"


def test_highly_compressed_archive_is_rejected():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("xl/workbook.xml", b"0" * (5 * 1024 * 1024))
    with pytest.raises(UploadRejected) as error:
        validate_xlsx_bytes(buffer.getvalue())
    assert error.value.code in {"suspicious_compression", "archive_too_large"}


def test_original_filename_is_stripped_of_paths():
    assert safe_original_name(r"C:\temp\..\evil\run.xlsx") == "run.xlsx"
    assert safe_original_name("") == "upload.xlsx"


def test_hash_is_stable():
    data = synthetic_xlsx_bytes()
    assert sha256_bytes(data) == sha256_bytes(data)
    assert len(sha256_bytes(data)) == 64
