"""Dilution and retest cycle (016).

Rules enforced here, not in the UI:

* the first reading is never deleted or rewritten: every dilution, retest request and
  reading points at it with ``PROTECT`` (FR-002, constitution §3);
* a dilution needs a factor greater than zero, a unit and a reason; nothing supplies
  a default factor (FR-001, FR-005);
* a reading selection needs a reason and an actor, and only one selection per
  element is active at a time; a new selection marks the old one as superseded
  instead of deleting it (FR-004, constitution §6);
* the event rows are append-only; the only later change is the single forward step
  that supersedes a selection or closes a cycle (FR-006).
"""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q


class RetestError(ValueError):
    """A refused retest operation with a stable machine code."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class RetestCycle(models.Model):
    """The retest work of one sample: open while work continues, then closed once."""

    class Status(models.TextChoices):
        OPEN = "open", "باز"
        CLOSED = "closed", "بسته"

    sample = models.ForeignKey(
        "imports.Sample",
        on_delete=models.PROTECT,
        related_name="retest_cycles",
        help_text="نمونهٔ هدف نگاشت شناسه؛ گزارش از همین مسیر نمونه را پیدا می‌کند.",
    )
    method_version = models.ForeignKey(
        "rules.MethodVersion",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="retest_cycles",
        help_text="نسخهٔ روشی که نتیجه را خارج از محدوده اعلام کرد؛ خالی یعنی نامشخص.",
    )
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.OPEN
    )
    reason = models.CharField(max_length=500, blank=True, default="")
    opened_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    opened_at = models.DateTimeField(auto_now_add=True)
    closed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    closed_at = models.DateTimeField(null=True, blank=True)
    close_reason = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        ordering = ("-opened_at", "-id")
        constraints = [
            # FR-006: one open cycle per sample; a second request continues the same
            # cycle instead of splitting the trail.
            models.UniqueConstraint(
                fields=("sample",),
                condition=Q(status="open"),
                name="uniq_open_cycle_per_sample",
            ),
        ]

    def __str__(self) -> str:
        return f"cycle {self.pk or '-'} {self.sample_id} ({self.status})"

    def save(self, *args, **kwargs):
        if self.pk:
            stored = (
                type(self)
                .objects.filter(pk=self.pk)
                .values("status", "sample_id", "method_version_id")
                .first()
            )
            if stored is not None:
                if stored["sample_id"] != self.sample_id:
                    raise RetestError(
                        "cycle_sample_locked",
                        "نمونهٔ چرخهٔ رقیق‌سازی پس از ثبت تغییر نمی‌کند.",
                    )
                if (
                    stored["status"] == self.Status.CLOSED
                    and self.status == self.Status.OPEN
                ):
                    raise RetestError(
                        "cycle_reopen_refused",
                        "چرخهٔ بسته دوباره باز نمی‌شود؛ چرخهٔ تازه با دلیل باز کنید.",
                    )
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RetestError("cycle_not_deletable", "حذف چرخهٔ رقیق‌سازی مجاز نیست.")


class AppendOnlyModel(models.Model):
    """A row written once; a rewrite or a delete is refused (constitution §3)."""

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise RetestError(
                "append_only", "این رکورد فقط‌افزودنی است؛ بازنویسی مجاز نیست."
            )
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RetestError(
            "append_only", "این رکورد فقط‌افزودنی است؛ حذف مجاز نیست."
        )


class DilutionEvent(AppendOnlyModel):
    """One recorded dilution of a reading; the value is stored as recorded (FR-001).

    Nothing here multiplies the reading: the factor and the observed value are
    recorded so a reader can reproduce the step, and the new concentration comes
    from a retest reading, never from an invented product.
    """

    cycle = models.ForeignKey(
        RetestCycle, on_delete=models.PROTECT, related_name="dilutions"
    )
    base_reading = models.ForeignKey(
        "imports.RunReading",
        on_delete=models.PROTECT,
        related_name="dilution_events",
        help_text="قرائت اولیه؛ حفظ می‌شود و حذف آن ممنوع است.",
    )
    element = models.CharField(max_length=8)
    observed_value = models.DecimalField(max_digits=24, decimal_places=10)
    unit = models.CharField(max_length=32)
    dilution_factor = models.DecimalField(max_digits=12, decimal_places=6)
    reason = models.CharField(max_length=500)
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
        constraints = [
            models.CheckConstraint(
                condition=Q(dilution_factor__gt=0), name="dilution_factor_positive"
            ),
            models.CheckConstraint(
                condition=~Q(unit=""), name="dilution_unit_required"
            ),
            models.CheckConstraint(
                condition=~Q(reason=""), name="dilution_reason_required"
            ),
            models.CheckConstraint(
                condition=~Q(element=""), name="dilution_element_required"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.element} x{self.dilution_factor}"


class RetestRequest(AppendOnlyModel):
    """A recorded request to read the sample again (FR-003)."""

    class Status(models.TextChoices):
        OPEN = "open", "در انتظار قرائت"
        RECEIVED = "received", "قرائت ثبت شد"

    cycle = models.ForeignKey(
        RetestCycle, on_delete=models.PROTECT, related_name="requests"
    )
    base_reading = models.ForeignKey(
        "imports.RunReading",
        on_delete=models.PROTECT,
        related_name="retest_requests",
    )
    element = models.CharField(max_length=8)
    reason = models.CharField(max_length=500)
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.OPEN
    )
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
        constraints = [
            models.CheckConstraint(
                condition=~Q(reason=""), name="retest_request_reason_required"
            ),
        ]

    def __str__(self) -> str:
        return f"retest {self.element} ({self.status})"


class RetestReading(AppendOnlyModel):
    """A new reading of the same sample, kept beside the first one (FR-003)."""

    request = models.ForeignKey(
        RetestRequest, on_delete=models.PROTECT, related_name="readings"
    )
    reading = models.ForeignKey(
        "imports.RunReading",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="retest_readings",
        help_text="ردیف قرائت تازه در فایل دستگاه؛ خالی یعنی مقدار دستی ثبت شده است.",
    )
    value = models.DecimalField(max_digits=24, decimal_places=10, null=True, blank=True)
    unit = models.CharField(max_length=32, blank=True, default="")
    device_label = models.CharField(max_length=120, blank=True, default="")
    method_version = models.ForeignKey(
        "rules.MethodVersion",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="retest_readings",
    )
    recorded_by = models.ForeignKey(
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
            models.CheckConstraint(
                condition=Q(value__isnull=False) | Q(reading__isnull=False),
                name="retest_reading_has_a_source",
            ),
        ]

    def __str__(self) -> str:
        return f"retest {self.request_id}: {self.value}"


class ReadingSelection(models.Model):
    """The reading an expert declares valid for one element (FR-004).

    The row is written once. The only later change is a single forward step: a newer
    selection marks this row as superseded, and the older reading stays in place.
    """

    cycle = models.ForeignKey(
        RetestCycle, on_delete=models.PROTECT, related_name="selections"
    )
    element = models.CharField(max_length=8)
    selected_reading = models.ForeignKey(
        "imports.RunReading",
        on_delete=models.PROTECT,
        related_name="selected_in",
    )
    superseded_reading = models.ForeignKey(
        "imports.RunReading",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="superseded_in",
        help_text="قرائت جایگزین‌شده؛ حفظ می‌شود و در گزارش «جایگزین» است.",
    )
    reason = models.CharField(max_length=500)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    supersedes = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="superseded_by",
    )
    superseded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-created_at", "-id")
        constraints = [
            models.CheckConstraint(
                condition=~Q(reason=""), name="selection_reason_required"
            ),
            # FR-004: one active selection per element; the partial condition keeps
            # the superseded rows from blocking a later decision.
            models.UniqueConstraint(
                fields=("cycle", "element"),
                condition=Q(superseded_at__isnull=True),
                name="uniq_active_selection_per_element",
            ),
        ]

    @property
    def is_active(self) -> bool:
        return self.superseded_at is None

    def save(self, *args, **kwargs):
        if self.pk:
            stored = (
                type(self)
                .objects.filter(pk=self.pk)
                .values(
                    "cycle_id",
                    "element",
                    "selected_reading_id",
                    "superseded_reading_id",
                    "reason",
                    "superseded_at",
                )
                .first()
            )
            if stored is not None:
                if stored["superseded_at"] is not None:
                    raise RetestError(
                        "selection_locked", "این انتخاب قبلاً جایگزین شده است."
                    )
                changed = {
                    name
                    for name in (
                        "cycle_id",
                        "element",
                        "selected_reading_id",
                        "superseded_reading_id",
                        "reason",
                    )
                    if getattr(self, name) != stored[name]
                }
                if changed:
                    raise RetestError(
                        "selection_locked",
                        "انتخاب قرائت بازنویسی نمی‌شود؛ انتخاب تازه ثبت کنید.",
                    )
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RetestError(
            "selection_not_deletable", "حذف انتخاب قرائت مجاز نیست."
        )

    def __str__(self) -> str:
        return f"{self.element}: reading {self.selected_reading_id}"


__all__ = [
    "DilutionEvent",
    "ReadingSelection",
    "RetestCycle",
    "RetestError",
    "RetestReading",
    "RetestRequest",
]
