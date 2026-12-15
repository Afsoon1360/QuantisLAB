"""Sample payloads; bringer details are only shown to a role allowed to see them."""
from __future__ import annotations

from rest_framework import serializers

from apps.accounts.roles import (
    CAPABILITY_RESULTS_APPROVE,
    CAPABILITY_RULES_APPROVE,
    capabilities_for_user,
)

from ..models import Sample
from ..services.tracking import STATUS_LABELS, normalize_elements


class SampleCreateSerializer(serializers.Serializer):
    project = serializers.IntegerField()
    case = serializers.IntegerField(required=False, allow_null=True)
    origin = serializers.ChoiceField(choices=Sample.Origin.choices)
    client_reference = serializers.CharField(
        max_length=120, required=False, allow_blank=True
    )
    bringer_name = serializers.CharField(max_length=120, required=False, allow_blank=True)
    bringer_org = serializers.CharField(max_length=160, required=False, allow_blank=True)
    bringer_phone = serializers.CharField(max_length=32, required=False, allow_blank=True)
    bringer_address = serializers.CharField(max_length=300, required=False, allow_blank=True)
    bringer_landline = serializers.CharField(max_length=32, required=False, allow_blank=True)
    bringer_national_id = serializers.CharField(
        max_length=20, required=False, allow_blank=True
    )
    sample_type = serializers.CharField(max_length=80, required=False, allow_blank=True)
    quantity = serializers.DecimalField(
        max_digits=24, decimal_places=10, required=False, allow_null=True
    )
    quantity_unit = serializers.CharField(max_length=32, required=False, allow_blank=True)
    container_count = serializers.IntegerField(required=False, allow_null=True)
    description = serializers.CharField(required=False, allow_blank=True)
    sample_location = serializers.CharField(max_length=200, required=False, allow_blank=True)
    priority = serializers.ChoiceField(
        choices=["normal", "urgent"], required=False, default="normal"
    )
    receiver_name = serializers.CharField(max_length=120, required=False, allow_blank=True)
    accepted_at = serializers.DateTimeField(required=False, allow_null=True)


class OriginChangeSerializer(serializers.Serializer):
    origin = serializers.ChoiceField(choices=Sample.Origin.choices)
    # An empty reason is refused by the service with a 409 code, so callers get the
    # same "reason_required" contract as the result-review path.
    reason = serializers.CharField(max_length=500, allow_blank=True)


class TestRequestCreateSerializer(serializers.Serializer):
    test_type = serializers.IntegerField()
    method_version = serializers.IntegerField(required=False, allow_null=True)
    # FR-008: the service checks each symbol against the method (or the registry).
    requested_elements = serializers.ListField(
        child=serializers.CharField(max_length=8), required=False, default=list
    )
    note = serializers.CharField(max_length=500, required=False, allow_blank=True)
    confirm_duplicate = serializers.BooleanField(required=False, default=False)

    def validate_requested_elements(self, value):
        return normalize_elements(value)


class StatusChangeSerializer(serializers.Serializer):
    status = serializers.CharField(max_length=16)
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True)
    allow_backward = serializers.BooleanField(required=False, default=False)


class VoidSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, allow_blank=True)


def can_see_bringer(user) -> bool:
    capabilities = capabilities_for_user(user)
    return bool(
        {CAPABILITY_RESULTS_APPROVE, CAPABILITY_RULES_APPROVE} & capabilities
    )


def sample_payload(sample: Sample, *, user) -> dict:
    data = {
        "id": sample.pk,
        "reception_number": sample.reception_number,
        "project": sample.project_id,
        "project_code": sample.project.code,
        "case": sample.case_id,
        "client_reference": sample.client_reference,
        "origin": sample.origin,
        "accepted_at": sample.accepted_at.isoformat(),
        "jalali_date": f"{sample.jalali_year:04d}-{sample.jalali_month:02d}",
        "status": sample.status,
        "status_label": STATUS_LABELS.get(sample.status, sample.status),
        "case_code": sample.case.code if sample.case_id else None,
        "voided_at": sample.voided_at.isoformat() if sample.voided_at else None,
        "void_reason": sample.void_reason,
        "sample_type": sample.sample_type,
        "quantity": str(sample.quantity) if sample.quantity is not None else None,
        "quantity_unit": sample.quantity_unit,
        "container_count": sample.container_count,
        "description": sample.description,
        "sample_location": sample.sample_location,
        "priority": sample.priority,
        "priority_label": sample.get_priority_display(),
        "receiver_name": sample.receiver_name,
    }
    if can_see_bringer(user):
        data["bringer"] = {
            "name": sample.bringer_name,
            "org": sample.bringer_org,
            "phone": sample.bringer_phone,
            "address": sample.bringer_address,
            "landline": sample.bringer_landline,
            "national_id": sample.bringer_national_id,
        }
    return data
