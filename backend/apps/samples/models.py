"""Project files, sample reception and the monthly Jalali counter (007).

The reception number is issued once and never rewritten; every later change to origin
or project is a reason-bearing event, not an edit of the original decision.
"""
from __future__ import annotations

from django.conf import settings
from django.db import models


class SampleError(ValueError):
    """A refused sample operation with a stable code."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class Project(models.Model):
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=200)
    customer_name = models.CharField(max_length=200, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("code",)

    def __str__(self) -> str:
        return f"{self.code} — {self.name}"


class Case(models.Model):
    """A case file inside a project; samples always belong to exactly one project."""

    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="cases")
    code = models.CharField(max_length=40)
    title = models.CharField(max_length=200, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("project__code", "code")
        constraints = [
            models.UniqueConstraint(
                fields=("project", "code"), name="uniq_case_code_per_project"
            )
        ]

    def __str__(self) -> str:
        return f"{self.project.code}/{self.code}"


class ReceptionCounter(models.Model):
    """Monthly counter row; it is locked with ``select_for_update`` while issuing."""

    year = models.PositiveIntegerField()
    month = models.PositiveSmallIntegerField()
    last_value = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("year", "month"), name="uniq_counter_month"),
            models.CheckConstraint(
                condition=models.Q(month__gte=1) & models.Q(month__lte=12),
                name="counter_month_range",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.year:04d}-{self.month:02d}: {self.last_value}"


class Sample(models.Model):
    """A received laboratory sample with an immutable, monthly Jalali number."""

    class Origin(models.TextChoices):
        INTERNAL = "internal", "داخلی"
        EXTERNAL = "external", "خارجی"

    class Status(models.TextChoices):
        """The tracking path of one sample (017 FR-002).

        ``voided`` replaces a delete: the row and its history stay readable.
        """

        ACCEPTED = "accepted", "پذیرش‌شده"
        QUEUED = "queued", "در صف آزمایش"
        RESULTED = "resulted", "نتیجه ثبت شد"
        REVIEWED = "reviewed", "بازبینی‌شده"
        REPORTED = "reported", "گزارش‌شده"
        VOIDED = "voided", "باطل"

    reception_number = models.CharField(max_length=16, unique=True)
    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="samples")
    case = models.ForeignKey(
        Case, null=True, blank=True, on_delete=models.PROTECT, related_name="samples"
    )
    client_reference = models.CharField(max_length=120, blank=True, default="")
    origin = models.CharField(max_length=16, choices=Origin.choices)
    bringer_name = models.CharField(max_length=120, blank=True, default="")
    bringer_org = models.CharField(max_length=160, blank=True, default="")
    bringer_phone = models.CharField(max_length=32, blank=True, default="")
    # Optional contact details of the bringer (024 FR-001/FR-002); blank means
    # "not given" and is never filled with an invented value.
    bringer_address = models.CharField(max_length=300, blank=True, default="")
    bringer_landline = models.CharField(max_length=32, blank=True, default="")
    bringer_national_id = models.CharField(max_length=20, blank=True, default="")
    # Sample description and follow-up fields from spec §4.1 (024 FR-001).
    sample_type = models.CharField(max_length=80, blank=True, default="")
    quantity = models.DecimalField(max_digits=24, decimal_places=10, null=True, blank=True)
    quantity_unit = models.CharField(max_length=32, blank=True, default="")
    container_count = models.PositiveSmallIntegerField(null=True, blank=True)
    description = models.TextField(blank=True, default="")
    sample_location = models.CharField(max_length=200, blank=True, default="")
    priority = models.CharField(
        max_length=16,
        choices=[("normal", "عادی"), ("urgent", "فوری")],
        default="normal",
    )
    receiver_name = models.CharField(max_length=120, blank=True, default="")
    accepted_at = models.DateTimeField()
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.ACCEPTED
    )
    voided_at = models.DateTimeField(null=True, blank=True)
    void_reason = models.CharField(max_length=500, blank=True, default="")
    jalali_year = models.PositiveIntegerField()
    jalali_month = models.PositiveSmallIntegerField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-accepted_at", "-id")
        constraints = [
            models.UniqueConstraint(
                fields=("project", "client_reference"),
                condition=~models.Q(client_reference=""),
                name="uniq_client_reference_per_project",
            ),
            models.CheckConstraint(
                condition=models.Q(jalali_month__gte=1) & models.Q(jalali_month__lte=12),
                name="sample_jalali_month_range",
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__isnull=True) | models.Q(quantity__gt=0),
                name="sample_quantity_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(container_count__isnull=True)
                | models.Q(container_count__gte=1),
                name="sample_container_count_positive",
            ),
        ]

    def __str__(self) -> str:
        return self.reception_number

    def save(self, *args, **kwargs):
        if self.pk:
            stored = type(self).objects.filter(pk=self.pk).values(
                "reception_number", "project_id", "jalali_year", "jalali_month"
            ).first()
            if stored and stored["reception_number"] != self.reception_number:
                raise SampleError(
                    "reception_number_immutable", "شمارهٔ پذیرش صادرشده تغییر نمی‌کند."
                )
            if stored and (
                stored["project_id"] != self.project_id
                or stored["jalali_year"] != self.jalali_year
                or stored["jalali_month"] != self.jalali_month
            ):
                raise SampleError(
                    "sample_identity_immutable",
                    "پروژه و ماه پذیرش نمونه پس از ثبت تغییر نمی‌کنند.",
                )
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise SampleError("sample_not_deletable", "حذف نمونهٔ پذیرش‌شده مجاز نیست.")


class TestRequest(models.Model):
    """One test asked for a sample: type, optional method and the asked elements (FR-001).

    ``requested_elements`` is checked against the method's allowed elements (FR-008) or
    against the active element registry when no method is named yet; an unknown symbol
    is refused instead of stored silently.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار"
        IN_PROGRESS = "in_progress", "در حال انجام"
        COMPLETED = "completed", "انجام‌شده"
        CANCELLED = "cancelled", "لغو‌شده"

    sample = models.ForeignKey(
        Sample, on_delete=models.PROTECT, related_name="test_requests"
    )
    test_type = models.ForeignKey(
        "labconfig.TestType", on_delete=models.PROTECT, related_name="test_requests"
    )
    method_version = models.ForeignKey(
        "rules.MethodVersion",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="test_requests",
        help_text="روش درخواستی؛ خالی یعنی روش هنوز تعیین نشده است.",
    )
    requested_elements = models.JSONField(default=list, blank=True)
    element_warning = models.BooleanField(
        default=False,
        help_text="درخواست بدون عنصر؛ با هشدار صریح ثبت شده است.",
    )
    duplicate_confirmed = models.BooleanField(
        default=False,
        help_text="درخواست تکراری فقط با تأیید صریح ثبت می‌شود.",
    )
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PENDING
    )
    note = models.CharField(max_length=500, blank=True, default="")
    requested_by = models.ForeignKey(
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
        return f"request {self.pk or '-'} {self.sample_id} ({self.status})"

    def delete(self, *args, **kwargs):
        raise SampleError(
            "request_not_deletable",
            "درخواست آزمون حذف نمی‌شود؛ وضعیت آن را لغو کنید.",
        )


class DeviceListTemplate(models.Model):
    """A versioned column set of the instrument list (018 FR-003).

    The approved version never changes: a different column order or set is a new
    draft version, and only the scientific role may approve it. Until the device
    format is approved (Q15), the general template is issued with a plain warning.
    """

    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        APPROVED = "approved", "تأییدشده"
        RETIRED = "retired", "منسوخ"

    code = models.CharField(max_length=40, default="general")
    version_number = models.PositiveIntegerField(default=1)
    columns = models.JSONField(default=list)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.DRAFT
    )
    is_general = models.BooleanField(
        default=True,
        help_text="قالب عمومی؛ برای دستگاه آزموده و تأیید نشده است.",
    )
    note = models.CharField(max_length=500, blank=True, default="")
    created_by = models.ForeignKey(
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
    retired_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("code", "-version_number")
        constraints = [
            models.UniqueConstraint(
                fields=("code", "version_number"),
                name="uniq_device_template_version",
            ),
            models.CheckConstraint(
                condition=models.Q(version_number__gte=1),
                name="device_template_version_positive",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.code} v{self.version_number} ({self.status})"

    def save(self, *args, **kwargs):
        if self.pk:
            stored = (
                type(self)
                .objects.filter(pk=self.pk)
                .values("columns", "code", "version_number", "status")
                .first()
            )
            if stored and stored["status"] in (
                self.Status.APPROVED,
                self.Status.RETIRED,
            ):
                if (
                    list(self.columns) != list(stored["columns"])
                    or self.code != stored["code"]
                    or self.version_number != stored["version_number"]
                ):
                    raise SampleError(
                        "template_locked",
                        "نسخهٔ تأییدشده/منسوخ قالب تغییر نمی‌کند؛ نسخهٔ جدید بسازید.",
                    )
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise SampleError(
            "template_not_deletable", "نسخهٔ قالب حذف نمی‌شود؛ آن را منسوخ کنید."
        )


class DeviceListExport(models.Model):
    """One issued instrument list: filters, actor, time, size, hash and counts (FR-007)."""

    class Format(models.TextChoices):
        CSV = "csv", "CSV"
        XLSX = "xlsx", "XLSX"

    template = models.ForeignKey(
        DeviceListTemplate,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="exports",
    )
    export_format = models.CharField(max_length=8, choices=Format.choices)
    filters = models.JSONField(default=dict, blank=True)
    row_count = models.PositiveIntegerField(default=0)
    excluded_voided = models.PositiveIntegerField(default=0)
    file_sha256 = models.CharField(max_length=64)
    file_name = models.CharField(max_length=200)
    export_label = models.CharField(max_length=200, blank=True, default="")
    created_by = models.ForeignKey(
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
            raise SampleError("append_only", "رکورد خروجی فهرست فقط افزودنی است.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise SampleError("append_only", "رکورد خروجی فهرست حذف نمی‌شود.")

    def __str__(self) -> str:
        return f"device list {self.export_format} {self.row_count} rows"


class SampleStatusEvent(models.Model):
    """Append-only record of one status step of a sample (FR-002, constitution §7)."""

    sample = models.ForeignKey(
        Sample, on_delete=models.PROTECT, related_name="status_events"
    )
    from_status = models.CharField(max_length=16, blank=True, default="")
    to_status = models.CharField(
        max_length=16, choices=Sample.Status.choices
    )
    reason = models.CharField(max_length=500, blank=True, default="")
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
            raise SampleError("append_only", "رویدادهای وضعیت فقط افزودنی هستند.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise SampleError("append_only", "رویدادهای وضعیت فقط افزودنی هستند.")

    def __str__(self) -> str:
        return f"{self.sample_id}: {self.from_status or '—'} → {self.to_status}"


class SampleChangeEvent(models.Model):
    """Append-only record of a change to a sample after reception (FR-007)."""

    class Action(models.TextChoices):
        ORIGIN_CHANGED = "origin_changed", "تغییر منشأ"
        CASE_CHANGED = "case_changed", "تغییر پرونده"

    sample = models.ForeignKey(Sample, on_delete=models.PROTECT, related_name="events")
    action = models.CharField(max_length=32, choices=Action.choices)
    reason = models.CharField(max_length=500)
    detail = models.JSONField(default=dict, blank=True)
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
            raise SampleError("append_only", "رویدادهای نمونه فقط افزودنی هستند.")
        return super().save(*args, **kwargs)
