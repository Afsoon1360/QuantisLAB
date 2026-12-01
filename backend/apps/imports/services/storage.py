"""Private storage of raw instrument files.

Rules (spec v2.1 §6.2, constitution §3 and §10):
* the raw file is stored outside the static/media-for-browsing area and never served;
* the SHA-256 of the raw bytes is the identity used for duplicate detection;
* invalid, oversized or ZIP-bomb-shaped uploads are rejected before any write.
"""
from __future__ import annotations

import hashlib
import io
import os
import re
import zipfile
from pathlib import Path

from django.conf import settings
from django.utils import timezone

MAX_UPLOAD_BYTES = 25 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 200 * 1024 * 1024
MAX_COMPRESSION_RATIO = 100
XLSX_MAGIC = b"PK\x03\x04"

UPLOAD_SUBDIR = "instrument-uploads"


class UploadRejected(Exception):
    """Raised when an upload must not be stored at all."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def safe_original_name(name: str) -> str:
    """Keep the original name for traceability but strip any path component."""
    base = os.path.basename(name or "").strip() or "upload.xlsx"
    return re.sub(r"[\x00-\x1f]", "_", base)[:255]


def check_declared_size(size: int | None) -> None:
    """Reject an oversized upload from its declared size, before reading it."""
    if size is not None and size > MAX_UPLOAD_BYTES:
        raise UploadRejected(
            "file_too_large",
            f"حجم فایل بیش از حد مجاز ({MAX_UPLOAD_BYTES // (1024 * 1024)} مگابایت) است.",
        )


def validate_xlsx_bytes(data: bytes) -> None:
    """Reject anything that is not a plausible, safely-sized XLSX payload."""
    if not data:
        raise UploadRejected("empty_file", "فایل خالی است.")
    check_declared_size(len(data))
    if not data.startswith(XLSX_MAGIC):
        raise UploadRejected(
            "not_xlsx",
            "محتوای فایل یک فایل XLSX معتبر نیست (پسوند کافی نیست).",
        )

    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            infos = archive.infolist()
            if not infos:
                raise UploadRejected("not_xlsx", "فایل XLSX هیچ محتوایی ندارد.")
            total = 0
            for info in infos:
                total += info.file_size
                if total > MAX_UNCOMPRESSED_BYTES:
                    raise UploadRejected(
                        "archive_too_large",
                        "محتوای استخراج‌شدهٔ فایل بیش از حد مجاز است.",
                    )
                if info.compress_size and (
                    info.file_size / info.compress_size > MAX_COMPRESSION_RATIO
                ):
                    raise UploadRejected(
                        "suspicious_compression",
                        "ساختار فشرده‌سازی فایل مشکوک است و پذیرفته نشد.",
                    )
            if not any(info.filename.endswith(".xml") for info in infos):
                raise UploadRejected("not_xlsx", "ساختار داخلی فایل XLSX معتبر نیست.")
    except zipfile.BadZipFile as exc:  # pragma: no cover - defensive
        raise UploadRejected("not_xlsx", "فایل XLSX خراب است.") from exc


def private_upload_root() -> Path:
    return Path(settings.MEDIA_ROOT) / UPLOAD_SUBDIR


def store_private_bytes(data: bytes, sha256: str) -> str:
    """Write the raw bytes once and return the path relative to MEDIA_ROOT."""
    now = timezone.now()
    relative = Path(UPLOAD_SUBDIR) / f"{now:%Y}" / f"{now:%m}" / f"{sha256}.xlsx"
    absolute = Path(settings.MEDIA_ROOT) / relative
    absolute.parent.mkdir(parents=True, exist_ok=True)
    if not absolute.exists():
        temporary = absolute.with_suffix(".xlsx.part")
        temporary.write_bytes(data)
        os.replace(temporary, absolute)
    return relative.as_posix()
