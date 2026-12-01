from django.contrib import admin

from .models import AuditEvent, MeasuredValue, ParseIssue, RunReading, UploadedFile


class RunReadingInline(admin.TabularInline):
    model = RunReading
    extra = 0
    can_delete = False
    readonly_fields = ("sheet", "row_number", "sequence_no", "raw_sample_id", "kind")


@admin.register(UploadedFile)
class UploadedFileAdmin(admin.ModelAdmin):
    list_display = ("original_filename", "sha256", "parse_status", "uploaded_at", "uploaded_by")
    list_filter = ("parse_status",)
    search_fields = ("original_filename", "sha256")
    readonly_fields = ("sha256", "storage_path", "size_bytes", "uploaded_at", "parse_finished_at")
    inlines = [RunReadingInline]


@admin.register(MeasuredValue)
class MeasuredValueAdmin(admin.ModelAdmin):
    list_display = ("element", "wavelength_nm", "unit", "raw_text", "value_state", "source_cell")
    list_filter = ("value_state", "unit")
    search_fields = ("element", "active_header", "source_sheet")


@admin.register(ParseIssue)
class ParseIssueAdmin(admin.ModelAdmin):
    list_display = ("severity", "code", "sheet", "cell", "message")
    list_filter = ("severity",)


@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    """Read-only: the audit trail is append-only and never edited from the panel."""

    list_display = ("created_at", "action", "actor", "sha256_short", "source_file")
    list_filter = ("action",)
    search_fields = ("file_sha256",)
    readonly_fields = ("actor", "action", "source_file", "file_sha256", "details", "created_at")

    @admin.display(description="SHA-256")
    def sha256_short(self, obj: AuditEvent) -> str:
        return (obj.file_sha256 or "")[:12]

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False
