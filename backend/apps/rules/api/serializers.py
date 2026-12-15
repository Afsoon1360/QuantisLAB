"""Whitelist-only input shapes (FR-010).

Every serializer refuses a key it does not declare, so no free-form formula, extra
column or hidden threshold can reach the models through the API.
"""
from __future__ import annotations

from rest_framework import serializers


class StrictSerializer(serializers.Serializer):
    """Reject undeclared fields instead of silently ignoring them."""

    def to_internal_value(self, data):
        if hasattr(data, "keys"):
            unknown = sorted(set(data.keys()) - set(self.fields))
            if unknown:
                raise serializers.ValidationError(
                    {
                        "code": "unknown_field",
                        "detail": "فیلدهای ناشناخته پذیرفته نمی‌شوند: "
                        + ", ".join(unknown),
                    }
                )
        return super().to_internal_value(data)


class MethodDraftSerializer(StrictSerializer):
    method_code = serializers.CharField(max_length=40)
    method_name = serializers.CharField(max_length=200, required=False, allow_blank=True)
    execution_mode = serializers.ChoiceField(
        choices=["off", "preview", "approved_auto"], required=False
    )
    is_hypothetical = serializers.BooleanField(required=False, default=False)
    valid_from = serializers.DateField(required=False, allow_null=True)
    valid_to = serializers.DateField(required=False, allow_null=True)
    note = serializers.CharField(max_length=500, required=False, allow_blank=True)


class MethodPatchSerializer(StrictSerializer):
    """Partial edit of a draft; the method code identifies the version, not an edit."""

    method_code = serializers.CharField(max_length=40, required=False)
    method_name = serializers.CharField(max_length=200, required=False, allow_blank=True)
    execution_mode = serializers.ChoiceField(
        choices=["off", "preview", "approved_auto"], required=False
    )
    valid_from = serializers.DateField(required=False, allow_null=True)
    valid_to = serializers.DateField(required=False, allow_null=True)
    note = serializers.CharField(max_length=500, required=False, allow_blank=True)


class ExecutionModeSerializer(StrictSerializer):
    mode = serializers.ChoiceField(choices=["off", "preview", "approved_auto"])
    note = serializers.CharField(max_length=500, required=False, allow_blank=True)


class ApprovalSerializer(StrictSerializer):
    note = serializers.CharField(max_length=500, required=False, allow_blank=True)
    override_reason = serializers.CharField(
        max_length=500, required=False, allow_blank=True
    )


class NoteSerializer(StrictSerializer):
    note = serializers.CharField(max_length=500, required=False, allow_blank=True)


class WavelengthSerializer(StrictSerializer):
    element = serializers.CharField(max_length=8)
    wavelength_nm = serializers.DecimalField(max_digits=9, decimal_places=4)
    unit = serializers.CharField(max_length=32)
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True)


class QcRuleDraftSerializer(StrictSerializer):
    rule_set_code = serializers.CharField(max_length=60)
    qc_type = serializers.ChoiceField(
        choices=[
            "crm_recovery",
            "duplicate_rsd",
            "internal_standard",
            "calibration_check",
            "near_loq",
        ]
    )
    comparison_basis = serializers.ChoiceField(
        choices=[
            "percent_of_certified",
            "percent_rsd",
            "absolute_concentration",
            "percent_of_initial",
        ]
    )
    unit = serializers.CharField(max_length=32, allow_blank=True)
    element = serializers.CharField(max_length=8, required=False, allow_blank=True)
    level_code = serializers.CharField(max_length=40, required=False, allow_blank=True)
    lower_limit = serializers.DecimalField(
        max_digits=24, decimal_places=10, required=False, allow_null=True
    )
    upper_limit = serializers.DecimalField(
        max_digits=24, decimal_places=10, required=False, allow_null=True
    )
    concentration_floor = serializers.DecimalField(
        max_digits=24, decimal_places=10, required=False, allow_null=True
    )
    concentration_floor_limit = serializers.DecimalField(
        max_digits=24, decimal_places=10, required=False, allow_null=True
    )
    method_version_id = serializers.IntegerField(required=False, allow_null=True)
    is_hypothetical = serializers.BooleanField(required=False, default=False)
    note = serializers.CharField(max_length=500, required=False, allow_blank=True)


class CorrectionRuleDraftSerializer(StrictSerializer):
    rule_set_code = serializers.CharField(max_length=60)
    correction_type = serializers.ChoiceField(
        choices=["blank_subtraction", "dilution_factor", "internal_standard_factor"]
    )
    unit = serializers.CharField(max_length=32, allow_blank=True)
    min_observed = serializers.DecimalField(
        max_digits=24, decimal_places=10, required=False, allow_null=True
    )
    max_factor = serializers.DecimalField(
        max_digits=24, decimal_places=10, required=False, allow_null=True
    )
    requires_unit_match = serializers.BooleanField(required=False, default=True)
    method_version_id = serializers.IntegerField(required=False, allow_null=True)
    is_hypothetical = serializers.BooleanField(required=False, default=False)
    note = serializers.CharField(max_length=500, required=False, allow_blank=True)


class MeasurementLimitSerializer(StrictSerializer):
    """One limit row; the kind is a declared choice, never free text (015 FR-001)."""

    element = serializers.CharField(max_length=8)
    limit_kind = serializers.ChoiceField(
        choices=["mdl", "loq", "low_report", "high_linear"]
    )
    value = serializers.DecimalField(
        max_digits=24, decimal_places=10, min_value=0
    )
    unit = serializers.CharField(max_length=32)
    meaning_confirmed = serializers.BooleanField(required=False, default=False)
    note = serializers.CharField(max_length=500, required=False, allow_blank=True)


class NumberPolicySerializer(StrictSerializer):
    element = serializers.CharField(max_length=8)
    significant_digits = serializers.IntegerField(min_value=1, max_value=6)
    rounding_mode = serializers.ChoiceField(
        choices=["half_up", "half_even"], required=False, default="half_up"
    )
    uncertainty_text = serializers.CharField(
        max_length=200, required=False, allow_blank=True
    )
    note = serializers.CharField(max_length=500, required=False, allow_blank=True)


class QualifierPolicySerializer(StrictSerializer):
    under_limit_style = serializers.ChoiceField(
        choices=["undefined", "less_than_limit", "report_raw"], required=False
    )
    over_limit_style = serializers.ChoiceField(
        choices=["undefined", "greater_than_limit", "review_only"], required=False
    )
    negative_behavior = serializers.ChoiceField(
        choices=["undefined", "report_raw", "less_than_limit"], required=False
    )
    zero_behavior = serializers.ChoiceField(
        choices=["undefined", "report_raw", "less_than_limit"], required=False
    )
    note = serializers.CharField(max_length=500, required=False, allow_blank=True)


class ReferenceMaterialSerializer(StrictSerializer):
    code = serializers.CharField(max_length=64)
    name = serializers.CharField(max_length=200, required=False, allow_blank=True)
    kind = serializers.ChoiceField(
        choices=["", "crm", "lcs", "icv", "ccv", "other"],
        required=False,
        allow_blank=True,
    )
    batch = serializers.CharField(max_length=120, required=False, allow_blank=True)
    certificate_ref = serializers.CharField(max_length=200, required=False, allow_blank=True)
    matrix = serializers.CharField(max_length=120, required=False, allow_blank=True)
    is_certified = serializers.BooleanField(required=False, default=True)
    valid_from = serializers.DateField(required=False, allow_null=True)
    valid_to = serializers.DateField(required=False, allow_null=True)
    note = serializers.CharField(max_length=500, required=False, allow_blank=True)


class PreviewRequestSerializer(StrictSerializer):
    """Hypothetical inputs for one rule preview (012 T004).

    Only a declared control kind selects an implemented formula; the client can never
    send a formula string.
    """

    rule_id = serializers.IntegerField()
    qc_kind = serializers.ChoiceField(
        choices=["recovery", "blank", "matrix_spike", "duplicate", "rsd"]
    )
    unit = serializers.CharField(max_length=32, required=False, allow_blank=True)
    observed = serializers.DecimalField(
        max_digits=24, decimal_places=10, required=False, allow_null=True
    )
    reference = serializers.DecimalField(
        max_digits=24, decimal_places=10, required=False, allow_null=True
    )
    spiked = serializers.DecimalField(
        max_digits=24, decimal_places=10, required=False, allow_null=True
    )
    unspiked = serializers.DecimalField(
        max_digits=24, decimal_places=10, required=False, allow_null=True
    )
    added = serializers.DecimalField(
        max_digits=24, decimal_places=10, required=False, allow_null=True
    )
    first = serializers.DecimalField(
        max_digits=24, decimal_places=10, required=False, allow_null=True
    )
    second = serializers.DecimalField(
        max_digits=24, decimal_places=10, required=False, allow_null=True
    )
    readings = serializers.ListField(
        child=serializers.DecimalField(max_digits=24, decimal_places=10),
        required=False,
        allow_empty=True,
    )
    concentration = serializers.DecimalField(
        max_digits=24, decimal_places=10, required=False, allow_null=True
    )


class ReferenceValueSerializer(StrictSerializer):
    element = serializers.CharField(max_length=8)
    certified_value = serializers.DecimalField(max_digits=24, decimal_places=10)
    unit = serializers.CharField(max_length=32, allow_blank=True)
    uncertainty = serializers.DecimalField(
        max_digits=24, decimal_places=10, required=False, allow_null=True
    )
    valid_from = serializers.DateField(required=False, allow_null=True)
    valid_to = serializers.DateField(required=False, allow_null=True)
