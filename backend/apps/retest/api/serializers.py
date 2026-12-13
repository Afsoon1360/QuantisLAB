"""Whitelist-only input shapes for the retest API (016).

The same rule as the rest of the API: an undeclared key is refused, so no free text
can become a stored scientific value.
"""
from __future__ import annotations

from rest_framework import serializers

from apps.rules.api.serializers import StrictSerializer


class CycleOpenSerializer(StrictSerializer):
    sample_id = serializers.IntegerField()
    method_version_id = serializers.IntegerField(required=False, allow_null=True)
    reason = serializers.CharField(max_length=500, required=False, allow_blank=True)


class DilutionSerializer(StrictSerializer):
    cycle_id = serializers.IntegerField()
    base_reading_id = serializers.IntegerField()
    element = serializers.CharField(max_length=8)
    observed_value = serializers.DecimalField(max_digits=24, decimal_places=10)
    unit = serializers.CharField(max_length=32)
    dilution_factor = serializers.DecimalField(
        max_digits=12, decimal_places=6, min_value=0
    )
    reason = serializers.CharField(max_length=500)


class RetestRequestSerializer(StrictSerializer):
    cycle_id = serializers.IntegerField()
    base_reading_id = serializers.IntegerField()
    element = serializers.CharField(max_length=8)
    reason = serializers.CharField(max_length=500)


class RetestReadingSerializer(StrictSerializer):
    request_id = serializers.IntegerField()
    value = serializers.DecimalField(
        max_digits=24, decimal_places=10, required=False, allow_null=True
    )
    unit = serializers.CharField(max_length=32, required=False, allow_blank=True)
    device_label = serializers.CharField(max_length=120, required=False, allow_blank=True)
    method_version_id = serializers.IntegerField(required=False, allow_null=True)
    reading_id = serializers.IntegerField(required=False, allow_null=True)


class SelectionSerializer(StrictSerializer):
    cycle_id = serializers.IntegerField()
    element = serializers.CharField(max_length=8)
    selected_reading_id = serializers.IntegerField()
    superseded_reading_id = serializers.IntegerField(required=False, allow_null=True)
    reason = serializers.CharField(max_length=500)


class CloseSerializer(StrictSerializer):
    reason = serializers.CharField(max_length=500)


__all__ = [
    "CloseSerializer",
    "CycleOpenSerializer",
    "DilutionSerializer",
    "RetestReadingSerializer",
    "RetestRequestSerializer",
    "SelectionSerializer",
]
