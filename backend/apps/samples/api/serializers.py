"""Sample payloads; bringer details are only shown to a role allowed to see them."""
from __future__ import annotations

from rest_framework import serializers

from apps.accounts.roles import (
    CAPABILITY_RESULTS_APPROVE,
    CAPABILITY_RULES_APPROVE,
    capabilities_for_user,
)

from ..models import Sample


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
    accepted_at = serializers.DateTimeField(required=False, allow_null=True)


class OriginChangeSerializer(serializers.Serializer):
    origin = serializers.ChoiceField(choices=Sample.Origin.choices)
    # An empty reason is refused by the service with a 409 code, so callers get the
    # same "reason_required" contract as the result-review path.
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
    }
    if can_see_bringer(user):
        data["bringer"] = {
            "name": sample.bringer_name,
            "org": sample.bringer_org,
            "phone": sample.bringer_phone,
        }
    return data
