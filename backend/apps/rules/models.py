"""Versioned methods, QC rules and correction rules (004 FR-001 … FR-014).

Rules enforced here, not in the UI:
* a version moves ``draft → approved → retired`` and the number only increases;
* an approved or retired version can never be edited in place: its only permitted
  change is the forward status transition, and any other write raises
  :class:`ImmutableVersionError` (application level) and is refused by the PostgreSQL
  trigger installed in migration ``0002``;
* approved versions are immutable data, so a change is a new draft created from them;
* no scientific default exists in this module: every limit, unit, wavelength and
  reference value comes from a stored, approved version.
"""
from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import F, Q


class ImmutableVersionError(ValueError):
    """Raised when an approved/retired rule version would be rewritten or deleted."""


class VersionedRuleQuerySet(models.QuerySet):
    """Bulk write paths are closed: a version changes through the service layer."""

    def update(self, **kwargs):
        raise ImmutableVersionError(
            "نسخه‌های قواعد با update گروهی تغییر نمی‌کنند؛ نسخهٔ جدید بسازید."
        )

    def delete(self):
        raise ImmutableVersionError(
            "حذف نسخهٔ قواعد مجاز نیست؛ نسخه را منسوخ (retired) کنید."
        )


class VersionedRule(models.Model):
    """Shared draft/approved/retired lifecycle with an in-place edit guard."""

    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        APPROVED = "approved", "مصوب"
        RETIRED = "retired", "منسوخ"

    EXECUTION_MODES = [
        ("off", "خاموش"),
        ("preview", "پیش‌نمایش"),
        ("approved_auto", "خودکار مصوب"),
    ]

    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.DRAFT
    )
    version_number = models.PositiveIntegerField()
    is_hypothetical = models.BooleanField(
        default=False,
        help_text="نسخهٔ فرضی هرگز مجوز approved_auto یا خروجی رسمی نمی‌گیرد.",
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
    updated_at = models.DateTimeField(auto_now=True)
    # The approved version a draft was derived from; keeps the chain reconstructable.
    source_version = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="derived_versions",
    )

    objects = VersionedRuleQuerySet.as_manager()

    #: The only columns an approved/retired version may still change.
    # ``execution_mode`` is a run policy, not a scientific limit: it may change on an
    # approved method, but only through the audited service (FR-004) and never in the
    # opposite direction (approved → draft).
    TRANSITION_FIELDS = frozenset(
        {
            "status",
            "approved_by",
            "approved_at",
            "retired_at",
            "updated_at",
            "execution_mode",
        }
    )
    LOCKED_STATUSES = (Status.APPROVED, Status.RETIRED)

    class Meta:
        abstract = True

    def stored_row(self) -> dict | None:
        if not self.pk:
            return None
        return type(self).objects.filter(pk=self.pk).values().first()

    def save(self, *args, **kwargs):
        stored = self.stored_row()
        if stored is not None and stored["status"] in self.LOCKED_STATUSES:
            changed = {
                field.attname
                for field in self._meta.concrete_fields
                if getattr(self, field.attname) != stored.get(field.attname)
            }
            illegal = changed - self.TRANSITION_FIELDS
            if illegal:
                raise ImmutableVersionError(
                    "نسخهٔ مصوب/منسوخ قابل ویرایش نیست ("
                    + ", ".join(sorted(illegal))
                    + "); یک نسخهٔ جدید پیش‌نویس بسازید."
                )
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ImmutableVersionError(
            "حذف نسخهٔ قواعد مجاز نیست؛ نسخه را منسوخ (retired) کنید."
        )


class MethodVersion(VersionedRule):
    """One version of a measurement method: execution mode and base wavelengths."""

    method_code = models.CharField(max_length=40)
    method_name = models.CharField(max_length=200, blank=True, default="")
    execution_mode = models.CharField(
        max_length=16, choices=VersionedRule.EXECUTION_MODES, default="off"
    )
    valid_from = models.DateField(null=True, blank=True)
    valid_to = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ("method_code", "-version_number")
        constraints = [
            models.UniqueConstraint(
                fields=("method_code", "version_number"),
                name="uniq_method_version_number",
            ),
            # FR-012: a hypothetical version may never run automatically.
            models.CheckConstraint(
                condition=~(Q(is_hypothetical=True) & Q(execution_mode="approved_auto")),
                name="hypothetical_method_not_approved_auto",
            ),
            models.CheckConstraint(
                condition=Q(version_number__gte=1),
                name="method_version_number_positive",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.method_code} v{self.version_number} ({self.status})"


class MethodWavelength(models.Model):
    """The base wavelength a method prescribes for one element (FR-006, A09)."""

    method_version = models.ForeignKey(
        MethodVersion, on_delete=models.CASCADE, related_name="wavelengths"
    )
    element = models.CharField(max_length=8)
    base_wavelength_nm = models.DecimalField(max_digits=9, decimal_places=4)
    unit = models.CharField(max_length=32)
    reason = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        ordering = ("element",)
        constraints = [
            models.UniqueConstraint(
                fields=("method_version", "element"),
                name="uniq_base_wavelength_per_element",
            ),
            models.CheckConstraint(
                condition=Q(base_wavelength_nm__gt=0),
                name="base_wavelength_positive",
            ),
            models.CheckConstraint(
                condition=~Q(unit=""),
                name="base_wavelength_unit_required",
            ),
        ]

    def save(self, *args, **kwargs):
        if self.method_version_id:
            status = (
                MethodVersion.objects.filter(pk=self.method_version_id)
                .values_list("status", flat=True)
                .first()
            )
            if status in (MethodVersion.Status.APPROVED, MethodVersion.Status.RETIRED):
                raise ImmutableVersionError(
                    "طول‌موج مبنا روی نسخهٔ مصوب/منسوخ تغییر نمی‌کند؛ نسخهٔ جدید بسازید."
                )
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.method_version_id:
            status = (
                MethodVersion.objects.filter(pk=self.method_version_id)
                .values_list("status", flat=True)
                .first()
            )
            if status in (MethodVersion.Status.APPROVED, MethodVersion.Status.RETIRED):
                raise ImmutableVersionError("حذف طول‌موج مبنا از نسخهٔ مصوب مجاز نیست.")
        return super().delete(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.element} @ {self.base_wavelength_nm} nm"


class QcRuleVersion(VersionedRule):
    """A versioned QC criterion for one (element, level, type) domain.

    A rule carries its own limits and unit; nothing here supplies a global default
    such as "20 percent" (FR-007).
    """

    QC_TYPES = [
        ("crm_recovery", "بازیابی ماده مرجع"),
        ("duplicate_rsd", "تکرارپذیری (RSD)"),
        ("internal_standard", "استاندارد داخلی"),
        ("calibration_check", "بررسی خطی بودن کالیبراسیون"),
        ("near_loq", "نزدیک حد تعیین کمی"),
    ]
    COMPARISON_BASES = [
        ("percent_of_certified", "درصد مقدار گواهی‌شده"),
        ("percent_rsd", "درصد RSD"),
        ("absolute_concentration", "غلظت مطلق"),
        ("percent_of_initial", "درصد مقدار آغازین"),
    ]

    rule_set_code = models.CharField(max_length=60)
    method_version = models.ForeignKey(
        MethodVersion,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="qc_rules",
    )
    qc_type = models.CharField(max_length=32, choices=QC_TYPES)
    element = models.CharField(max_length=8, blank=True, default="")
    level_code = models.CharField(max_length=40, blank=True, default="")
    comparison_basis = models.CharField(max_length=32, choices=COMPARISON_BASES)
    unit = models.CharField(max_length=32)
    lower_limit = models.DecimalField(max_digits=24, decimal_places=10, null=True, blank=True)
    upper_limit = models.DecimalField(max_digits=24, decimal_places=10, null=True, blank=True)
    #: Concentration below which the method prescribes a different criterion (A24).
    concentration_floor = models.DecimalField(
        max_digits=24, decimal_places=10, null=True, blank=True
    )
    concentration_floor_limit = models.DecimalField(
        max_digits=24, decimal_places=10, null=True, blank=True
    )

    class Meta:
        ordering = ("rule_set_code", "-version_number")
        constraints = [
            models.UniqueConstraint(
                fields=("rule_set_code", "version_number"),
                name="uniq_qc_rule_version_number",
            ),
            models.CheckConstraint(
                condition=~Q(unit=""), name="qc_rule_unit_required"
            ),
            models.CheckConstraint(
                condition=Q(lower_limit__isnull=False) | Q(upper_limit__isnull=False),
                name="qc_rule_has_a_limit",
            ),
            models.CheckConstraint(
                condition=(
                    (Q(lower_limit__isnull=True) | Q(lower_limit__gt=0))
                    & (Q(upper_limit__isnull=True) | Q(upper_limit__gt=0))
                ),
                name="qc_rule_limits_positive",
            ),
            models.CheckConstraint(
                condition=(
                    Q(lower_limit__isnull=True)
                    | Q(upper_limit__isnull=True)
                    | Q(lower_limit__lte=F("upper_limit"))
                ),
                name="qc_rule_limits_ordered",
            ),
            models.CheckConstraint(
                condition=Q(version_number__gte=1),
                name="qc_rule_version_number_positive",
            ),
            models.CheckConstraint(
                condition=Q(concentration_floor__isnull=True) | Q(concentration_floor__gt=0),
                name="qc_rule_floor_positive",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.rule_set_code} v{self.version_number} ({self.qc_type})"


class CorrectionRuleVersion(VersionedRule):
    """A permitted correction type with its guards; never a free formula (FR-010)."""

    CORRECTION_TYPES = [
        ("blank_subtraction", "کسر شاهد"),
        ("dilution_factor", "ضریب رقت"),
        ("internal_standard_factor", "ضریب استاندارد داخلی"),
    ]

    rule_set_code = models.CharField(max_length=60)
    method_version = models.ForeignKey(
        MethodVersion,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="correction_rules",
    )
    correction_type = models.CharField(max_length=32, choices=CORRECTION_TYPES)
    unit = models.CharField(max_length=32)
    min_observed = models.DecimalField(
        max_digits=24, decimal_places=10, null=True, blank=True
    )
    max_factor = models.DecimalField(
        max_digits=24, decimal_places=10, null=True, blank=True
    )
    requires_unit_match = models.BooleanField(default=True)
    allow_extrapolation = models.BooleanField(default=False)

    class Meta:
        ordering = ("rule_set_code", "-version_number")
        constraints = [
            models.UniqueConstraint(
                fields=("rule_set_code", "version_number"),
                name="uniq_correction_rule_version_number",
            ),
            models.CheckConstraint(
                condition=~Q(unit=""), name="correction_rule_unit_required"
            ),
            # Constitution §6: no out-of-range drift extrapolation, ever.
            models.CheckConstraint(
                condition=Q(allow_extrapolation=False),
                name="correction_rule_no_extrapolation",
            ),
            models.CheckConstraint(
                condition=Q(min_observed__isnull=True) | Q(min_observed__gt=0),
                name="correction_rule_min_observed_positive",
            ),
            models.CheckConstraint(
                condition=Q(max_factor__isnull=True) | Q(max_factor__gt=0),
                name="correction_rule_max_factor_positive",
            ),
            models.CheckConstraint(
                condition=Q(version_number__gte=1),
                name="correction_rule_version_number_positive",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.rule_set_code} v{self.version_number} ({self.correction_type})"


class RuleApprovalEvent(models.Model):
    """Append-only approval trail for every version kind (FR-009)."""

    class Action(models.TextChoices):
        SUBMITTED = "submitted", "ثبت پیش‌نویس"
        APPROVED = "approved", "تأیید"
        REJECTED = "rejected", "رد"
        RETIRED = "retired", "منسوخ‌سازی"
        EXECUTION_MODE_CHANGED = "execution_mode_changed", "تغییر حالت اجرا"
        SECOND_EYE_OVERRIDE = "second_eye_override", "نقض اصل چشم دوم"

    method_version = models.ForeignKey(
        MethodVersion,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="approval_events",
    )
    qc_rule_version = models.ForeignKey(
        QcRuleVersion,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="approval_events",
    )
    correction_rule_version = models.ForeignKey(
        CorrectionRuleVersion,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="approval_events",
    )
    action = models.CharField(max_length=32, choices=Action.choices)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    actor_username = models.CharField(max_length=150, blank=True, default="")
    note = models.CharField(max_length=500, blank=True, default="")
    detail = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-id")
        indexes = [models.Index(fields=("action", "created_at"))]

    def __str__(self) -> str:
        return f"{self.action} by {self.actor_username}"

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            raise ImmutableVersionError("RuleApprovalEvent rows are append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):  # pragma: no cover - defensive
        raise ImmutableVersionError("RuleApprovalEvent rows are append-only")


class ReferenceMaterial(models.Model):
    """A reference material; its values are entered by hand in this slice (FR-005)."""

    code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=200, blank=True, default="")
    is_certified = models.BooleanField(default=True)
    valid_from = models.DateField(null=True, blank=True)
    valid_to = models.DateField(null=True, blank=True)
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
        ordering = ("code",)

    def __str__(self) -> str:
        return f"{self.code} — {self.name}".strip()


class ReferenceValue(models.Model):
    """A certified element value; a missing row means "unknown", never "accepted"."""

    material = models.ForeignKey(
        ReferenceMaterial, on_delete=models.CASCADE, related_name="values"
    )
    element = models.CharField(max_length=8)
    certified_value = models.DecimalField(max_digits=24, decimal_places=10)
    unit = models.CharField(max_length=32)
    uncertainty = models.DecimalField(
        max_digits=24, decimal_places=10, null=True, blank=True
    )
    valid_from = models.DateField(null=True, blank=True)
    valid_to = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ("material", "element")
        constraints = [
            models.UniqueConstraint(
                fields=("material", "element"), name="uniq_reference_value_per_element"
            ),
            models.CheckConstraint(
                condition=Q(certified_value__gt=0), name="reference_value_positive"
            ),
            models.CheckConstraint(
                condition=~Q(unit=""), name="reference_value_unit_required"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.material.code} {self.element} = {self.certified_value} {self.unit}"


class VersionPin(models.Model):
    """Pins a run/result to concrete version ids, never to "the latest" (FR-011)."""

    method_version = models.ForeignKey(
        MethodVersion, on_delete=models.PROTECT, related_name="pins"
    )
    qc_rule_version = models.ForeignKey(
        QcRuleVersion, on_delete=models.PROTECT, related_name="pins"
    )
    correction_rule_version = models.ForeignKey(
        CorrectionRuleVersion,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="pins",
    )
    subject_label = models.CharField(max_length=120, blank=True, default="")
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
        ordering = ("-created_at", "-id")

    def __str__(self) -> str:
        return f"{self.subject_label or 'pin'}: {self.method_version_id}/{self.qc_rule_version_id}"
