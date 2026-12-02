"""Request/response shapes for review and report endpoints (006)."""
from __future__ import annotations

from rest_framework import serializers

from ..models import ReportVersion


class ResultVersionRequest(serializers.Serializer):
    """A manual result change; the reason is mandatory (A19)."""

    value = serializers.DecimalField(max_digits=24, decimal_places=10, required=False)
    unit = serializers.CharField(max_length=32, required=False, allow_blank=True)
    reason = serializers.CharField(max_length=500)


class ReportRequest(serializers.Serializer):
    result_set = serializers.IntegerField()
    kind = serializers.ChoiceField(
        choices=ReportVersion.Kind.choices, default=ReportVersion.Kind.CUSTOMER
    )
    report_number = serializers.CharField(max_length=40, required=False, allow_blank=True)
    template = serializers.IntegerField(required=False, allow_null=True)


class ResultVersionResponse(serializers.Serializer):
    version_no = serializers.IntegerField()
    value = serializers.CharField(allow_null=True)
    unit = serializers.CharField()
    status = serializers.CharField()
    reason = serializers.CharField()
