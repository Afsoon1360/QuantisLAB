"""Helpers that build stored (synthetic) files with given raw identifiers.

Everything here is invented test data; no laboratory file or person identifier is used.
"""
from __future__ import annotations

import itertools

from apps.imports.models import RunReading, Sample, UploadedFile

_counter = itertools.count(1)

DEFAULT_IDS = ("s1", "ncs5", "blk")


def make_sample(code: str, project_code: str = "SYNTHETIC") -> Sample:
    return Sample.objects.create(code=code, project_code=project_code)


def stored_file(
    *,
    filename: str = "synthetic-mapping.xlsx",
    raw_ids: tuple[str, ...] = DEFAULT_IDS,
    parse_status: str = UploadedFile.ParseStatus.NEEDS_MAPPING,
) -> UploadedFile:
    """Create an UploadedFile with one reading per raw identifier, plus two per id."""
    index = next(_counter)
    uploaded = UploadedFile.objects.create(
        original_filename=filename,
        sha256=f"{index:064d}",
        storage_path=f"instrument-uploads/2026/12/{index}.xlsx",
        size_bytes=1,
        parse_status=parse_status,
    )

    sequence = 0
    for raw_id in raw_ids:
        for repeat in range(1, 3):
            sequence += 1
            RunReading.objects.create(
                source_file=uploaded,
                sheet="Corrected Intensities",
                row_number=sequence,
                sequence_no=sequence,
                raw_sample_id=raw_id,
                read_at_text=f"2026-12-01 08:0{repeat}",
            )
    return uploaded


def reading_of(uploaded: UploadedFile, raw_id: str) -> RunReading:
    return RunReading.objects.filter(source_file=uploaded, raw_sample_id=raw_id).first()
