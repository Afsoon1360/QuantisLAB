"""Raw import models: file -> reading -> measured value -> parse issue.

Design rules (spec v2.1 §12, constitution §3):
* the stored raw file is immutable at application level and identified by SHA-256;
* every measured value keeps sheet, row, column, cell, active header, element,
  wavelength, unit and its semantic value state;
* nothing here evaluates QC, corrects a result or interprets an instrument code.
"""
from __future__ import annotations

from django.conf import settings
from django.db import models

from .parser.constants import PARSER_VERSION
from .parser.values import (
    EMPTY,
    GREATER_THAN,
    LESS_THAN,
    NEGATIVE,
    NUMERIC,
    PARSE_ERROR,
    TEXT,
    ZERO,
)


class UploadedFile(models.Model):
    class ParseStatus(models.TextChoices):
        UPLOADED = "FILE_UPLOADED", "بارگذاری شد"
        PARSED = "PARSED", "پارس شد"
        NEEDS_MAPPING = "NEEDS_MAPPING", "نیازمند نگاشت شناسه"
        FAILED = "PARSE_FAILED", "خطای پارس"

    original_filename = models.CharField(max_length=255)
    sha256 = models.CharField(max_length=64, db_index=True)
    storage_path = models.CharField(max_length=500)
    size_bytes = models.BigIntegerField()
    parser_version = models.CharField(max_length=40, default=PARSER_VERSION)
    parse_status = models.CharField(
        max_length=20, choices=ParseStatus.choices, default=ParseStatus.UPLOADED
    )
    parse_finished_at = models.DateTimeField(null=True, blank=True)
    duplicate_of = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="duplicates"
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-uploaded_at", "-id")
        indexes = [models.Index(fields=("sha256", "parse_status"))]

    def __str__(self) -> str:
        return f"{self.original_filename} ({self.sha256[:12]})"


class RunReading(models.Model):
    """One instrument row. The run/instrument link is added in a later approved slice."""

    KIND_UNKNOWN = "unknown"
    KIND_CHOICES = [(KIND_UNKNOWN, "نامشخص")]

    source_file = models.ForeignKey(
        UploadedFile, on_delete=models.CASCADE, related_name="readings"
    )
    sheet = models.CharField(max_length=120)
    row_number = models.IntegerField()
    sequence_no = models.IntegerField()
    raw_sample_id = models.CharField(max_length=255, blank=True, default="")
    read_at_text = models.CharField(max_length=120, blank=True, default="")
    kind = models.CharField(max_length=20, choices=KIND_CHOICES, default=KIND_UNKNOWN)
    device_fields = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ("sheet", "row_number")
        constraints = [
            models.UniqueConstraint(
                fields=("source_file", "sheet", "row_number"),
                name="uniq_reading_per_source_row",
            )
        ]

    def __str__(self) -> str:
        return f"{self.sheet}#{self.row_number} {self.raw_sample_id or '—'}"


class MeasuredValue(models.Model):
    VALUE_STATE_CHOICES = [
        (NUMERIC, "عددی"),
        (ZERO, "صفر"),
        (NEGATIVE, "منفی"),
        (TEXT, "متن"),
        (EMPTY, "خالی"),
        (LESS_THAN, "کمتر از حد"),
        (GREATER_THAN, "بیشتر از حد"),
        (PARSE_ERROR, "خطای خواندن"),
    ]

    reading = models.ForeignKey(
        RunReading, on_delete=models.CASCADE, related_name="values"
    )
    element = models.CharField(max_length=8)
    wavelength_nm = models.DecimalField(max_digits=9, decimal_places=4, null=True, blank=True)
    unit = models.CharField(max_length=32, blank=True, default="")
    active_header = models.CharField(max_length=120)
    raw_text = models.CharField(max_length=255, blank=True, default="")
    numeric_value = models.DecimalField(max_digits=24, decimal_places=10, null=True, blank=True)
    value_state = models.CharField(max_length=20, choices=VALUE_STATE_CHOICES)
    source_sheet = models.CharField(max_length=120)
    source_row = models.IntegerField()
    source_column = models.IntegerField()
    source_cell = models.CharField(max_length=16)

    class Meta:
        ordering = ("reading", "source_column")
        constraints = [
            # wavelength_nm is nullable, and PostgreSQL treats NULLs as distinct in a
            # UNIQUE constraint, so the previous tuple did not enforce uniqueness.
            # Uniqueness is therefore stated on columns that are always populated.
            models.UniqueConstraint(
                fields=("reading", "source_sheet", "source_cell"),
                name="uniq_value_per_source_cell",
            )
        ]
        indexes = [models.Index(fields=("element", "wavelength_nm"))]

    def __str__(self) -> str:
        return f"{self.element} {self.wavelength_nm or ''} {self.raw_text}".strip()


class ParseIssue(models.Model):
    SEVERITY_CHOICES = [("info", "اطلاع"), ("warning", "هشدار"), ("error", "خطا")]

    source_file = models.ForeignKey(
        UploadedFile, on_delete=models.CASCADE, related_name="issues"
    )
    severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES)
    code = models.CharField(max_length=60)
    sheet = models.CharField(max_length=120, blank=True, default="")
    cell = models.CharField(max_length=16, blank=True, default="")
    message = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("severity", "sheet", "id")

    def __str__(self) -> str:
        return f"{self.severity}: {self.code} ({self.sheet})"


class AuditEvent(models.Model):
    """Append-only record of who touched which raw file and when.

    There is deliberately no update or delete path: the admin registers the model
    read-only, and the API never exposes a write endpoint for it. ``source_file``
    is SET_NULL so a deleted file cannot erase the audit trail; the SHA-256 keeps
    the reference meaningful.
    """

    class Action(models.TextChoices):
        FILE_UPLOADED = "file_uploaded", "بارگذاری فایل"
        FILE_VIEWED = "file_viewed", "مشاهدهٔ پیش‌نمایش"
        STATUS_CHANGED = "status_changed", "تغییر وضعیت پردازش"

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    action = models.CharField(max_length=32, choices=Action.choices)
    source_file = models.ForeignKey(
        UploadedFile,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="audit_events",
    )
    file_sha256 = models.CharField(max_length=64, blank=True, default="")
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")
        indexes = [models.Index(fields=("action", "created_at"))]

    def __str__(self) -> str:
        return f"{self.action} {self.file_sha256[:12]} by {self.actor_id}"
