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
    accepted_at = models.DateTimeField()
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
