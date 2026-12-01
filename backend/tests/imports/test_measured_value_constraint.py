"""One cell may hold exactly one measured value, even when wavelength_nm is NULL.

PostgreSQL treats NULLs as distinct inside a UNIQUE constraint, so the previous
tuple (reading, source_sheet, source_cell, element, wavelength_nm, unit) did not
prevent a second row for the same cell when the wavelength was missing.
"""
from __future__ import annotations

import pytest
from django.db import IntegrityError, transaction

from apps.imports.models import MeasuredValue, RunReading, UploadedFile

pytestmark = pytest.mark.django_db


def _reading() -> RunReading:
    uploaded = UploadedFile.objects.create(
        original_filename="synthetic.xlsx",
        sha256="a" * 64,
        storage_path="instrument-uploads/2026/11/a.xlsx",
        size_bytes=1,
    )
    return RunReading.objects.create(
        source_file=uploaded,
        sheet="Corrected Intensities",
        row_number=1,
        sequence_no=1,
        raw_sample_id="s1",
    )


def _value(reading: RunReading, *, wavelength, element: str) -> MeasuredValue:
    return MeasuredValue.objects.create(
        reading=reading,
        element=element,
        wavelength_nm=wavelength,
        unit="wt%",
        active_header=f"{element} 396.153 (wt%)",
        raw_text="1.0",
        numeric_value="1.0",
        value_state="numeric",
        source_sheet="Corrected Intensities",
        source_row=1,
        source_column=2,
        source_cell="B1",
    )


def test_same_cell_is_rejected_when_wavelength_is_null():
    reading = _reading()
    _value(reading, wavelength=None, element="Al")

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            _value(reading, wavelength=None, element="Al")


def test_same_cell_is_rejected_even_with_a_different_element_and_wavelength():
    reading = _reading()
    _value(reading, wavelength=None, element="Al")

    with pytest.raises(IntegrityError):
        with transaction.atomic():
            _value(reading, wavelength="396.153", element="Fe")


def test_different_cells_are_accepted():
    reading = _reading()
    _value(reading, wavelength=None, element="Al")

    second = MeasuredValue.objects.create(
        reading=reading,
        element="Fe",
        wavelength_nm=None,
        unit="wt%",
        active_header="Fe 259.940 (wt%)",
        raw_text="2.0",
        numeric_value="2.0",
        value_state="numeric",
        source_sheet="Corrected Intensities",
        source_row=1,
        source_column=3,
        source_cell="C1",
    )

    assert MeasuredValue.objects.filter(reading=reading).count() == 2
    assert second.source_cell == "C1"
