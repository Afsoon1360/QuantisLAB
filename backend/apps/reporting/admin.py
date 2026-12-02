"""Admin registration is read-mostly: versions and issued reports are append-only."""
from django.contrib import admin

from .models import (
    AnonymizationRule,
    ExportTemplate,
    ReportDownloadEvent,
    ReportVersion,
    ResultSet,
    ResultVersion,
)


@admin.register(ResultVersion)
class ResultVersionAdmin(admin.ModelAdmin):
    list_display = ("result", "version_no", "value", "status", "reason", "created_at")
    list_filter = ("status",)
    search_fields = ("result__element", "reason")
    readonly_fields = ("created_at", "approved_at")

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ReportVersion)
class ReportVersionAdmin(admin.ModelAdmin):
    list_display = ("report_number", "revision", "kind", "status", "file_sha256", "created_at")
    list_filter = ("kind", "status")
    search_fields = ("report_number", "file_sha256")
    readonly_fields = ("file_sha256", "created_at")

    def has_delete_permission(self, request, obj=None):
        return False


admin.site.register(ResultSet)
admin.site.register(ExportTemplate)
admin.site.register(AnonymizationRule)
admin.site.register(ReportDownloadEvent)
