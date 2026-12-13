"""Read-only admin for the retest trail; changes go through the services only."""
from __future__ import annotations

from django.contrib import admin

from .models import DilutionEvent, ReadingSelection, RetestCycle, RetestReading, RetestRequest


class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False


@admin.register(RetestCycle)
class RetestCycleAdmin(ReadOnlyAdmin):
    list_display = ("id", "sample", "method_version", "status", "opened_at", "closed_at")
    list_filter = ("status",)


@admin.register(DilutionEvent)
class DilutionEventAdmin(ReadOnlyAdmin):
    list_display = ("id", "cycle", "element", "dilution_factor", "unit", "created_at")


@admin.register(RetestRequest)
class RetestRequestAdmin(ReadOnlyAdmin):
    list_display = ("id", "cycle", "element", "status", "created_at")


@admin.register(RetestReading)
class RetestReadingAdmin(ReadOnlyAdmin):
    list_display = ("id", "request", "value", "unit", "device_label", "created_at")


@admin.register(ReadingSelection)
class ReadingSelectionAdmin(ReadOnlyAdmin):
    list_display = ("id", "cycle", "element", "selected_reading", "superseded_at")
