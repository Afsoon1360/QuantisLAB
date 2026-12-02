"""Read-only admin for computed values: the engine owns every write."""
from __future__ import annotations

from django.contrib import admin

from .models import (
    CalculationTrace,
    CorrectionApplication,
    QcEvaluation,
    QcPairing,
    ResultValue,
)


class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request) -> bool:  # pragma: no cover - admin guard
        return False

    def has_change_permission(self, request, obj=None) -> bool:  # pragma: no cover
        return False

    def has_delete_permission(self, request, obj=None) -> bool:  # pragma: no cover
        return False


@admin.register(QcEvaluation)
class QcEvaluationAdmin(ReadOnlyAdmin):
    list_display = ("element", "qc_kind", "status", "value", "created_at")
    list_filter = ("status", "qc_kind")


@admin.register(ResultValue)
class ResultValueAdmin(ReadOnlyAdmin):
    list_display = ("element", "official_value", "unit", "status", "execution_mode")
    list_filter = ("status", "execution_mode")


@admin.register(CorrectionApplication)
class CorrectionApplicationAdmin(ReadOnlyAdmin):
    list_display = ("conversion", "status", "factor", "created_at")


@admin.register(CalculationTrace)
class CalculationTraceAdmin(ReadOnlyAdmin):
    list_display = ("result", "step_no", "label", "output_value")


@admin.register(QcPairing)
class QcPairingAdmin(ReadOnlyAdmin):
    list_display = ("pairing_kind", "base_reading", "paired_reading", "created_at")
