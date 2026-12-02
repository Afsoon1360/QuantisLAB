"""Models for QC evaluation, correction applications and computed result values (005).

Append-only rules:
* a ``ResultValue`` is written once per (measured value, method version): reprocessing
  the same file with the same method returns the stored row (reproducibility, A13),
  and a different rule version creates a new row instead of rewriting history (A31);
* ``CorrectionApplication`` and ``CalculationTrace`` rows are append-only so the path
  from a reported number back to its input stays intact.
"""
from __future__ import annotations

from django.db import models

from apps.imports.models import MeasuredValue, RunReading, UploadedFile
from apps.rules.models import CorrectionRuleVersion, MethodVersion, QcRuleVersion

from .corrections import ConversionType
from .qc_kinds import QcKind


class ImmutableTraceError(ValueError):
    """Raised when an append-only engine row would be rewritten or deleted."""


class QcEvaluation(models.Model):
    """One QC verdict with the exact rule that produced it (FR-009)."""

    class Status(models.TextChoices):
        ACCEPTED = "accepted", "قبول"
        REJECTED = "rejected", "رد"
        UNKNOWN = "unknown", "نامشخص"
        UNDEFINED_RULE = "undefined_rule", "قانون تعریف‌نشده"
        NEEDS_REVIEW = "needs_review", "نیازمند بررسی"

    source_file = models.ForeignKey(
        UploadedFile, on_delete=models.PROTECT, related_name="qc_evaluations"
    )
    reading = models.ForeignKey(
        RunReading,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="qc_evaluations",
    )
    element = models.CharField(max_length=8)
    qc_kind = models.CharField(max_length=20, choices=QcKind.choices)
    qc_type = models.CharField(max_length=32, blank=True, default="")
    rule = models.ForeignKey(
        QcRuleVersion, null=True, blank=True, on_delete=models.PROTECT, related_name="evaluations"
    )
    observed = models.DecimalField(max_digits=24, decimal_places=10, null=True, blank=True)
    reference = models.DecimalField(max_digits=24, decimal_places=10, null=True, blank=True)
    criterion = models.DecimalField(max_digits=24, decimal_places=10, null=True, blank=True)
    value = models.DecimalField(max_digits=24, decimal_places=10, null=True, blank=True)
    unit = models.CharField(max_length=32, blank=True, default="")
    status = models.CharField(max_length=20, choices=Status.choices)
    detail = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")
        indexes = [models.Index(fields=("source_file", "element", "qc_kind"))]

    def __str__(self) -> str:
        return f"{self.element} {self.qc_kind}: {self.status}"

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ImmutableTraceError("QcEvaluation rows are append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):  # pragma: no cover - defensive
        raise ImmutableTraceError("QcEvaluation rows are append-only")


class QcPairing(models.Model):
    """An approved pair for MS/MSD or duplicate evaluation (US6, FR-015)."""

    class Kind(models.TextChoices):
        MS = "ms", "نمونه و نمونهٔ افزوده"
        MSD = "msd", "تکرار نمونهٔ افزوده"
        DUPLICATE = "duplicate", "تکرار نمونه"

    source_file = models.ForeignKey(
        UploadedFile, on_delete=models.PROTECT, related_name="qc_pairings"
    )
    base_reading = models.ForeignKey(
        RunReading, on_delete=models.PROTECT, related_name="pairings_as_base"
    )
    paired_reading = models.ForeignKey(
        RunReading, on_delete=models.PROTECT, related_name="pairings_as_pair"
    )
    pairing_kind = models.CharField(max_length=16, choices=Kind.choices)
    created_by = models.ForeignKey(
        "auth.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")
        constraints = [
            models.UniqueConstraint(
                fields=("source_file", "base_reading", "paired_reading"),
                name="uniq_pairing_per_file_readings",
            ),
            models.CheckConstraint(
                condition=~(models.Q(base_reading=models.F("paired_reading"))),
                name="pairing_readings_differ",
            ),
        ]


class ResultValue(models.Model):
    """A computed value for one measured element; raw data is never modified."""

    class Status(models.TextChoices):
        OK = "ok", "محاسبه‌شده"
        NEEDS_REVIEW = "needs_review", "نیازمند بررسی"
        RETEST_OR_DILUTION_REQUIRED = "retest_or_dilution_required", "نیازمند رقیق‌سازی/قرائت مجدد"
        UNDEFINED = "undefined", "قانون تعریف‌نشده"

    source_file = models.ForeignKey(
        UploadedFile, on_delete=models.PROTECT, related_name="result_values"
    )
    reading = models.ForeignKey(
        RunReading, on_delete=models.PROTECT, related_name="result_values"
    )
    measured_value = models.ForeignKey(
        MeasuredValue, on_delete=models.PROTECT, related_name="result_values"
    )
    element = models.CharField(max_length=8)
    method_version = models.ForeignKey(
        MethodVersion, on_delete=models.PROTECT, related_name="result_values"
    )
    qc_evaluation = models.ForeignKey(
        QcEvaluation, null=True, blank=True, on_delete=models.PROTECT, related_name="results"
    )
    execution_mode = models.CharField(max_length=16)
    raw_value = models.DecimalField(max_digits=24, decimal_places=10, null=True, blank=True)
    proposed_value = models.DecimalField(
        max_digits=24, decimal_places=10, null=True, blank=True
    )
    official_value = models.DecimalField(
        max_digits=24, decimal_places=10, null=True, blank=True
    )
    unit = models.CharField(max_length=32, blank=True, default="")
    status = models.CharField(max_length=32, choices=Status.choices)
    note = models.CharField(max_length=500, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("reading", "element")
        constraints = [
            models.UniqueConstraint(
                fields=("measured_value", "method_version"),
                name="uniq_result_per_value_and_method",
            )
        ]
        indexes = [models.Index(fields=("source_file", "element", "status"))]

    def __str__(self) -> str:
        return f"{self.element} = {self.official_value} {self.unit}".strip()

    def save(self, *args, **kwargs):
        if self.pk:
            stored = type(self).objects.filter(pk=self.pk).values("official_value").first()
            if stored and stored["official_value"] != self.official_value:
                raise ImmutableTraceError(
                    "نتیجهٔ محاسبه‌شده بازنویسی نمی‌شود؛ نسخهٔ نتیجه تازه بسازید."
                )
        return super().save(*args, **kwargs)


class CorrectionApplication(models.Model):
    """One attempted conversion, applied or refused, with its factor (FR-009)."""

    class Status(models.TextChoices):
        APPLIED = "applied", "اعمال شد"
        REFUSED = "refused", "رد شد"

    result = models.ForeignKey(
        ResultValue, on_delete=models.PROTECT, related_name="corrections"
    )
    rule = models.ForeignKey(
        CorrectionRuleVersion,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="applications",
    )
    conversion = models.CharField(max_length=32, choices=ConversionType.choices)
    status = models.CharField(max_length=16, choices=Status.choices)
    input_value = models.DecimalField(max_digits=24, decimal_places=10, null=True, blank=True)
    factor = models.DecimalField(max_digits=24, decimal_places=10, null=True, blank=True)
    output_value = models.DecimalField(
        max_digits=24, decimal_places=10, null=True, blank=True
    )
    reason = models.CharField(max_length=500, blank=True, default="")
    detail = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")

    def __str__(self) -> str:
        return f"{self.conversion} {self.status}"

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ImmutableTraceError("CorrectionApplication rows are append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):  # pragma: no cover - defensive
        raise ImmutableTraceError("CorrectionApplication rows are append-only")


class CalculationTrace(models.Model):
    """Ordered, append-only steps that reproduce a result (FR-009, A13)."""

    result = models.ForeignKey(
        ResultValue, on_delete=models.PROTECT, related_name="traces"
    )
    step_no = models.PositiveIntegerField()
    label = models.CharField(max_length=80)
    input_value = models.DecimalField(max_digits=24, decimal_places=10, null=True, blank=True)
    output_value = models.DecimalField(
        max_digits=24, decimal_places=10, null=True, blank=True
    )
    detail = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("result", "step_no")
        constraints = [
            models.UniqueConstraint(
                fields=("result", "step_no"), name="uniq_trace_step_per_result"
            )
        ]

    def __str__(self) -> str:
        return f"{self.step_no}. {self.label}"

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ImmutableTraceError("CalculationTrace rows are append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):  # pragma: no cover - defensive
        raise ImmutableTraceError("CalculationTrace rows are append-only")
