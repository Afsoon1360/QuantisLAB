"""Retention policy, legal redaction requests and audit exports (020).

Rules:
* no automatic deletion ever; every redaction needs an explicit request and a
  second confirmation;
* scientific data (sample id, readings, results, reports) is never touched by
  redaction — only identity/contact fields are cleared;
* RetentionPolicy, RedactionRequest and AuditExport are append-friendly: a changed
  policy is a new row, a repeated redaction is recorded, never overwritten.
"""
from __future__ import annotations

from django.conf import settings
from django.db import models


class AuditError(ValueError):
    """A refused audit/redaction operation with a stable code."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class RetentionPolicy(models.Model):
    """A versioned personal-data retention rule (FR-001).

    ``days is None`` means "undefined": no record is ever reported as eligible
    until a real policy is approved by the system owner.
    """

    data_kind = models.CharField(max_length=64)
    days = models.PositiveIntegerField(null=True, blank=True)
    basis = models.CharField(max_length=300, blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")
        indexes = [models.Index(fields=("data_kind", "created_at"))]

    def __str__(self) -> str:
        return f"{self.data_kind}: {self.days if self.days is not None else 'undefined'} days"


class RedactionRequest(models.Model):
    """A two-step legal redaction of identity fields on one sample (FR-003)."""

    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار تأیید"
        APPROVED = "approved", "تأیید شد"
        COMPLETED = "completed", "انجام شد"
        REJECTED = "rejected", "رد شد"

    sample = models.ForeignKey(
        "samples.Sample",
        on_delete=models.PROTECT,
        related_name="redaction_requests",
    )
    reason = models.CharField(max_length=500)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.PENDING
    )
    result = models.CharField(max_length=300, blank=True, default="")
    requested_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-requested_at", "-id")

    def __str__(self) -> str:
        return f"redaction {self.pk or '-'} sample={self.sample_id} ({self.status})"

    @property
    def target(self):
        return self.sample

    @property
    def target_sample(self):
        return self.sample


class AuditExport(models.Model):
    """One extracted audit bundle (FR-007)."""

    from_date = models.DateTimeField(null=True, blank=True)
    to_date = models.DateTimeField(null=True, blank=True)
    event_type = models.CharField(max_length=64, blank=True, default="")
    filters = models.JSONField(default=dict, blank=True)
    row_count = models.PositiveIntegerField(default=0)
    file_name = models.CharField(max_length=200, blank=True, default="")
    file_sha256 = models.CharField(max_length=64, blank=True, default="")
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

    def __str__(self) -> str:
        return f"audit export {self.row_count} rows"