"""Private storage for generated report files (006 T014)."""
from __future__ import annotations

import hashlib
from pathlib import Path

from django.conf import settings
from django.utils import timezone

REPORT_SUBDIR = "reports"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def report_directory() -> Path:
    now = timezone.localtime()
    path = Path(settings.MEDIA_ROOT) / REPORT_SUBDIR / f"{now:%Y}" / f"{now:%m}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_report_file(data: bytes, *, name: str) -> tuple[Path, str]:
    """Write the report outside the public area and return its path and hash."""
    directory = report_directory()
    safe_name = Path(name).name or "report.xlsx"
    target = directory / safe_name
    target.write_bytes(data)
    return target, sha256_bytes(data)


__all__ = ["REPORT_SUBDIR", "report_directory", "save_report_file", "sha256_bytes"]
