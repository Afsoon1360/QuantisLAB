"""Request/response shapes for review and report endpoints (006)."""
from __future__ import annotations

from rest_framework import serializers

from ..models import ReportVersion


class ResultVersionRequest(serializers.Serializer):
    """A manual result change; the reason is mandatory (A19).

    ``expected_version_no`` is the optimistic lock the review screen sends: a stale
    value is refused instead of silently overwriting another reviewer's work.
    """

    value = serializers.DecimalField(max_digits=24, decimal_places=10, required=False)
    unit = serializers.CharField(max_length=32, required=False, allow_blank=True)
    # A blank reason is accepted by the field and refused by the service, so every
    # caller gets the same stable ``reason_required`` code (A19) instead of a field error.
    reason = serializers.CharField(max_length=500, allow_blank=True)
    expected_version_no = serializers.IntegerField(required=False, min_value=0)


class BulkApproveRequest(serializers.Serializer):
    """Bulk approval of reviewed rows; each id is re-validated on the server."""

    ids = serializers.ListField(
        child=serializers.IntegerField(), allow_empty=False, max_length=500
    )
    confirm = serializers.BooleanField(default=False)
    expected = serializers.DictField(child=serializers.IntegerField(), required=False)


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
