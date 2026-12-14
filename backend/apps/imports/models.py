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

from .parser.constants import KIND_LABELS, KIND_UNKNOWN, PARSER_VERSION, ROW_KINDS
from .parser.profiles import DEFAULT_PROFILE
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
        READY_FOR_QC = "READY_FOR_QC", "آمادهٔ ارزیابی"
        FAILED = "PARSE_FAILED", "خطای پارس"

    # The raw bytes are the identity of the file: these two fields never change.
    IMMUTABLE_FIELDS = ("sha256", "storage_path")

    original_filename = models.CharField(max_length=255)
    sha256 = models.CharField(max_length=64, db_index=True)
    storage_path = models.CharField(max_length=500)
    size_bytes = models.BigIntegerField()
    parser_version = models.CharField(max_length=40, default=PARSER_VERSION)
    # The instrument format that parsed this file (023 FR-005). A later profile with
    # its own version never rewrites this value, so an old record stays reproducible.
    parser_profile = models.CharField(max_length=40, default=DEFAULT_PROFILE)
    parse_status = models.CharField(
        max_length=20, choices=ParseStatus.choices, default=ParseStatus.UPLOADED
    )
    # Structural report of the nine expected sheets at parse time: name, present,
    # status and row count. It is a description of the file, never a result.
    sheet_summary = models.JSONField(default=list, blank=True)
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
    # The instrument session this raw file belongs to (010). Existing files keep
    # ``run = None``; nothing is guessed from the filename or the timestamps.
    run = models.ForeignKey(
        "labconfig.InstrumentRun",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="files",
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-uploaded_at", "-id")
        indexes = [models.Index(fields=("sha256", "parse_status"))]

    def __str__(self) -> str:
        return f"{self.original_filename} ({self.sha256[:12]})"

    def save(self, *args, **kwargs):
        if self.pk:
            stored = (
                type(self)
                .objects.filter(pk=self.pk)
                .values(*self.IMMUTABLE_FIELDS)
                .first()
            )
            if stored is not None:
                for field in self.IMMUTABLE_FIELDS:
                    if getattr(self, field) != stored[field]:
                        raise ValueError(f"{field} is immutable for UploadedFile")
        return super().save(*args, **kwargs)


class RunReading(models.Model):
    """One instrument row. The run/instrument link is added in a later approved slice."""

    KIND_UNKNOWN = KIND_UNKNOWN
    KIND_CHOICES = [(kind, KIND_LABELS[kind]) for kind in ROW_KINDS]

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


class Sample(models.Model):
    """Minimal laboratory sample record used as a mapping target.

    Full sample reception (origin, project, Jalali number) arrives in feature 007; this
    slice only needs a stable, human-entered code.
    """

    code = models.CharField(max_length=64, unique=True)
    project_code = models.CharField(max_length=64, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("code",)

    def __str__(self) -> str:
        return self.code


class SampleIdMapping(models.Model):
    """Explicit, human-approved link from a raw instrument id to a laboratory sample.

    Nothing here guesses: a mapping starts as ``draft`` and only an explicit approval
    turns it into ``approved``. Re-pointing an approved mapping resets it to draft, so a
    changed decision always needs a second approval (002 FR-002, FR-004, FR-008).
    """

    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        APPROVED = "approved", "تأییدشده"

    source_file = models.ForeignKey(
        UploadedFile, on_delete=models.CASCADE, related_name="mappings"
    )
    raw_text = models.CharField(max_length=255)
    sample = models.ForeignKey(Sample, on_delete=models.PROTECT, related_name="mappings")
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.DRAFT
    )
    reason = models.CharField(max_length=500, blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("source_file", "raw_text")
        constraints = [
            models.UniqueConstraint(
                fields=("source_file", "raw_text"),
                name="uniq_mapping_per_file_raw",
            )
        ]
        indexes = [models.Index(fields=("raw_text", "sample"))]

    def __str__(self) -> str:
        return f"{self.raw_text} -> {self.sample.code} ({self.status})"


class MappingEvent(models.Model):
    """Append-only record of every mapping or row-kind decision (002 FR-006)."""

    TARGET_MAPPING = "mapping"
    TARGET_ROW_KIND = "row_kind"
    TARGET_CHOICES = [
        (TARGET_MAPPING, "نگاشت شناسه"),
        (TARGET_ROW_KIND, "نوع ردیف"),
    ]

    source_file = models.ForeignKey(
        UploadedFile,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="mapping_events",
    )
    mapping = models.ForeignKey(
        SampleIdMapping,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="events",
    )
    reading = models.ForeignKey(
        RunReading,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="kind_events",
    )
    target = models.CharField(max_length=20, choices=TARGET_CHOICES)
    previous_value = models.CharField(max_length=255, blank=True, default="")
    new_value = models.CharField(max_length=255, blank=True, default="")
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    reason = models.CharField(max_length=500, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")
        indexes = [models.Index(fields=("target", "created_at"))]

    def __str__(self) -> str:
        return f"{self.target}: {self.previous_value} -> {self.new_value}"

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ValueError("MappingEvent rows are append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):  # pragma: no cover - defensive
        raise ValueError("MappingEvent rows are append-only")
