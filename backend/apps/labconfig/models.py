"""Base laboratory configuration: instruments, test types, elements, units, runs.

No scientific value is defaulted here (FR-007): limits, factors and wavelengths stay
empty until an approved method or rule set provides them. Nothing is hard-deleted;
inactive rows keep their history.
"""
from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.rules.models import MethodVersion


class LabConfigError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class _NoDeleteMixin(models.Model):
    class Meta:
        abstract = True

    def delete(self, *args, **kwargs):
        raise LabConfigError(
            "delete_forbidden",
            "حذف فیزیکی مجاز نیست؛ رکورد را غیرفعال کنید تا سابقه حفظ شود.",
        )


class Instrument(_NoDeleteMixin):
    """A device; ``has_tested_importer`` is separate from being active (FR-002)."""

    name = models.CharField(max_length=120)
    model = models.CharField(max_length=120)
    serial_number = models.CharField(max_length=120, blank=True, default="")
    is_active = models.BooleanField(default=True)
    has_tested_importer = models.BooleanField(default=False)
    note = models.CharField(max_length=500, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("name", "model")
        constraints = [
            models.UniqueConstraint(
                fields=("name", "model"), name="uniq_instrument_name_model"
            )
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.model})"

    @property
    def ready_for_import(self) -> bool:
        """Active is not enough: an importer must have been tested on this device."""
        return bool(self.is_active and self.has_tested_importer)


class TestType(_NoDeleteMixin):
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=160)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("code",)

    def __str__(self) -> str:
        return f"{self.code} — {self.name}"


class Element(_NoDeleteMixin):
    symbol = models.CharField(max_length=8, unique=True)
    name = models.CharField(max_length=120, blank=True, default="")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("symbol",)

    def __str__(self) -> str:
        return self.symbol


class Unit(_NoDeleteMixin):
    code = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=80, blank=True, default="")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("code",)

    def __str__(self) -> str:
        return self.code


class Matrix(_NoDeleteMixin):
    name = models.CharField(max_length=120, unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name


class InstrumentRun(_NoDeleteMixin):
    """One instrument session; a raw file is attached to exactly one run (FR-003)."""

    class Status(models.TextChoices):
        PLANNED = "planned", "برنامه‌ریزی‌شده"
        RUNNING = "running", "در حال اجرا"
        CLOSED = "closed", "بسته‌شده"

    instrument = models.ForeignKey(
        Instrument, on_delete=models.PROTECT, related_name="runs"
    )
    test_type = models.ForeignKey(
        TestType, on_delete=models.PROTECT, related_name="runs"
    )
    method_version = models.ForeignKey(
        MethodVersion,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="runs",
    )
    run_at = models.DateTimeField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PLANNED)
    note = models.CharField(max_length=500, blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-run_at", "-id")
        constraints = [
            models.CheckConstraint(
                condition=models.Q(run_at__isnull=False), name="run_has_time"
            )
        ]

    def __str__(self) -> str:
        return f"{self.instrument} @ {self.run_at:%Y-%m-%d %H:%M}"


class MethodElement(_NoDeleteMixin):
    """Allowed elements of one method version with their base unit (FR-004)."""

    method_version = models.ForeignKey(
        MethodVersion, on_delete=models.PROTECT, related_name="elements"
    )
    element = models.ForeignKey(Element, on_delete=models.PROTECT, related_name="method_links")
    unit = models.ForeignKey(Unit, on_delete=models.PROTECT, related_name="method_links")
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("method_version", "display_order", "element__symbol")
        constraints = [
            models.UniqueConstraint(
                fields=("method_version", "element"), name="uniq_method_element"
            )
        ]

    def __str__(self) -> str:
        return f"{self.method_version} / {self.element} ({self.unit})"


class SettingsChangeEvent(models.Model):
    """Append-only trace of base-configuration changes (FR-006)."""

    class Action(models.TextChoices):
        CREATED = "created", "ایجاد"
        UPDATED = "updated", "به‌روزرسانی"
        DEACTIVATED = "deactivated", "غیرفعال‌سازی"

    entity = models.CharField(max_length=40)
    entity_id = models.PositiveIntegerField()
    action = models.CharField(max_length=16, choices=Action.choices)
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
            raise LabConfigError("append_only", "رویدادهای تنظیمات فقط افزودنی هستند.")
        return super().save(*args, **kwargs)
