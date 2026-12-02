"""Read-only admin for the append-only approval trail (T032)."""
from __future__ import annotations

from django.contrib import admin

from .models import RuleApprovalEvent


@admin.register(RuleApprovalEvent)
class RuleApprovalEventAdmin(admin.ModelAdmin):
    list_display = ("action", "actor_username", "note", "created_at")
    list_filter = ("action",)
    search_fields = ("actor_username", "note")
    readonly_fields = [field.name for field in RuleApprovalEvent._meta.fields]

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False
