"""Versioned results, issued reports and anonymisation rules (006).

Rules enforced here:
* a result change always needs a non-empty reason and creates a new version;
* an approved result version and a published report are immutable data;
* a report points at the exact result versions it contains, so a later change never
  rewrites an issued file.
"""
from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.engine.models import ResultValue
from apps.imports.models import UploadedFile


class ImmutableReportError(ValueError):
    """Raised when an approved result or a published report would be rewritten."""


class ResultSet(models.Model):
    """A named group of computed results that a report is built from."""

    source_file = models.ForeignKey(
        UploadedFile, on_delete=models.PROTECT, related_name="result_sets"
    )
    label = models.CharField(max_length=200, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")

    def __str__(self) -> str:
        return self.label or f"result-set {self.pk}"


class ResultVersion(models.Model):
    """One reviewed version of a computed result; approved rows never change value."""

    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        APPROVED = "approved", "تأییدشده"

    result = models.ForeignKey(
        ResultValue, on_delete=models.PROTECT, related_name="versions"
    )
    version_no = models.PositiveIntegerField()
    value = models.DecimalField(max_digits=24, decimal_places=10, null=True, blank=True)
    unit = models.CharField(max_length=32, blank=True, default="")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    reason = models.CharField(max_length=500)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    supersedes = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="superseded_by"
    )

    class Meta:
        ordering = ("result", "-version_no")
        constraints = [
            models.UniqueConstraint(
                fields=("result", "version_no"), name="uniq_result_version_no"
            ),
            models.CheckConstraint(
                condition=models.Q(version_no__gte=1), name="result_version_positive"
            ),
            models.CheckConstraint(
                condition=~models.Q(reason=""), name="result_version_reason_required"
            ),
        ]

    def __str__(self) -> str:
        return f"result {self.result_id} v{self.version_no} ({self.status})"

    def save(self, *args, **kwargs):
        if self.pk:
            stored = (
                type(self).objects.filter(pk=self.pk).values("status", "value").first()
            )
            if stored and stored["status"] == self.Status.APPROVED:
                changing = (
                    stored["value"] != self.value
                    or type(self).objects.get(pk=self.pk).unit != self.unit
                )
                if changing:
                    raise ImmutableReportError(
                        "نسخهٔ تأییدشدهٔ نتیجه بازنویسی نمی‌شود؛ نسخهٔ جدید بسازید."
                    )
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ImmutableReportError("حذف نسخهٔ نتیجه مجاز نیست.")


class AnonymizationRule(models.Model):
    """A drop/replace rule applied to shareable output (FR-006, A25)."""

    class Action(models.TextChoices):
        DROP = "drop", "حذف"
        REPLACE = "replace", "جایگزینی"

    field_name = models.CharField(max_length=64)
    action = models.CharField(max_length=16, choices=Action.choices)
    replacement = models.CharField(max_length=64, blank=True, default="[حذف]")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("field_name",)
        constraints = [
            models.UniqueConstraint(
                fields=("field_name", "action"), name="uniq_anonymization_rule"
            )
        ]

    def __str__(self) -> str:
        return f"{self.field_name}: {self.action}"


class ExportTemplate(models.Model):
    """Element order and columns of an export; a new order is a new version."""

    name = models.CharField(max_length=64, default="procced")
    version = models.PositiveIntegerField(default=1)
    element_order = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)
    is_default = models.BooleanField(default=False)

    class Meta:
        ordering = ("name", "-version")
        constraints = [
            models.UniqueConstraint(
                fields=("name", "version"), name="uniq_export_template_version"
            )
        ]

    def __str__(self) -> str:
        return f"{self.name} v{self.version}"


class ReportVersion(models.Model):
    """An issued report file; published rows are immutable and keep their hash."""

    class Kind(models.TextChoices):
        CUSTOMER = "customer", "مشتری"
        INTERNAL = "internal", "بررسی داخلی"

    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        PUBLISHED = "published", "منتشرشده"

    result_set = models.ForeignKey(
        ResultSet, on_delete=models.PROTECT, related_name="reports"
    )
    report_number = models.CharField(max_length=40)
    revision = models.PositiveIntegerField(default=1)
    kind = models.CharField(max_length=16, choices=Kind.choices)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PUBLISHED
    )
    file_name = models.CharField(max_length=200, blank=True, default="")
    file_path = models.CharField(max_length=500, blank=True, default="")
    file_sha256 = models.CharField(max_length=64, blank=True, default="")
    #: Frozen copy of the limits of the reported method versions (015 FR-007): a later
    #: limit change never rewrites the numbers of an already issued report.
    limits_snapshot = models.JSONField(default=dict, blank=True)
    template = models.ForeignKey(
        ExportTemplate, null=True, blank=True, on_delete=models.PROTECT, related_name="reports"
    )
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")
        constraints = [
            models.UniqueConstraint(
                fields=("report_number", "revision"),
                name="uniq_report_number_revision",
            )
        ]

    def __str__(self) -> str:
        return f"{self.report_number} r{self.revision} ({self.kind})"

    def save(self, *args, **kwargs):
        if self.pk:
            stored = (
                type(self).objects.filter(pk=self.pk).values("status").first()
            )
            if stored and stored["status"] == self.Status.PUBLISHED:
                raise ImmutableReportError(
                    "گزارش منتشرشده تغییر نمی‌کند؛ نسخهٔ جدید بسازید."
                )
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ImmutableReportError("حذف گزارش منتشرشده مجاز نیست.")


class ReportDownloadEvent(models.Model):
    """Who downloaded which report file and when (FR-009, 021 FR-005)."""

    class FileKind(models.TextChoices):
        XLSX = "xlsx", "اکسل"
        PDF = "pdf", "پی‌دی‌اف"

    report = models.ForeignKey(
        ReportVersion, on_delete=models.PROTECT, related_name="downloads"
    )
    file_kind = models.CharField(
        max_length=8, choices=FileKind.choices, default=FileKind.XLSX
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ImmutableReportError("ReportDownloadEvent rows are append-only")
        return super().save(*args, **kwargs)


class PdfTemplate(models.Model):
    """The display template of an official PDF: header, footer and version (021 FR-001).

    A template is not a report version: it never changes a reported value. An
    official template must name its approver and keeps that content for good; a
    changed header is a new version.
    """

    name = models.CharField(max_length=64, default="official")
    version = models.PositiveIntegerField(default=1)
    title = models.CharField(max_length=200, default="گزارش نتایج آزمایشگاه")
    subtitle = models.CharField(max_length=200, blank=True, default="")
    footer_note = models.CharField(max_length=300, blank=True, default="")
    is_official = models.BooleanField(default=False)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("name", "-version")
        constraints = [
            models.UniqueConstraint(
                fields=("name", "version"), name="uniq_pdf_template_version"
            )
        ]

    def __str__(self) -> str:
        return f"{self.name} v{self.version}"

    def save(self, *args, **kwargs):
        if self.is_official and (self.approved_by_id is None or self.approved_at is None):
            raise ImmutableReportError(
                "قالب رسمی باید تأییدکننده و زمان تأیید داشته باشد."
            )
        if self.pk:
            stored = type(self).objects.filter(pk=self.pk).values("is_official").first()
            if stored and stored["is_official"]:
                raise ImmutableReportError(
                    "قالب PDF رسمی تغییر نمی‌کند؛ نسخهٔ تازه بسازید."
                )
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ImmutableReportError("حذف قالب PDF مجاز نیست.")


class PdfReport(models.Model):
    """One rendered PDF of one report version, with its size, pages and hash (021)."""

    report_version = models.ForeignKey(
        ReportVersion, on_delete=models.PROTECT, related_name="pdfs"
    )
    template = models.ForeignKey(
        PdfTemplate, null=True, blank=True, on_delete=models.PROTECT, related_name="pdfs"
    )
    file_name = models.CharField(max_length=200, blank=True, default="")
    file_path = models.CharField(max_length=500, blank=True, default="")
    file_sha256 = models.CharField(max_length=64, blank=True, default="")
    page_count = models.PositiveIntegerField(default=0)
    #: False means the template was missing or not approved: the file says «پیش‌نویس».
    is_official = models.BooleanField(default=False)
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")

    def __str__(self) -> str:
        return f"pdf {self.file_name or self.pk} of report {self.report_version_id}"

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ImmutableReportError("PDF صادرشده تغییر نمی‌کند؛ نسخهٔ تازه بسازید.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ImmutableReportError("حذف PDF صادرشده مجاز نیست.")
