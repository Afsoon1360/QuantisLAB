from django.contrib import admin

from .models import (
    AuditEvent,
    MappingEvent,
    MeasuredValue,
    ParseIssue,
    RunReading,
    Sample,
    SampleIdMapping,
    UploadedFile,
)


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


@admin.register(Sample)
class SampleAdmin(admin.ModelAdmin):
    """Sample codes are entered by the laboratory; full reception arrives in 007."""

    list_display = ("code", "project_code", "created_at")
    search_fields = ("code", "project_code")


@admin.register(SampleIdMapping)
class SampleIdMappingAdmin(admin.ModelAdmin):
    """Read-only: mappings must be created and approved through the service + API
    so that every decision appends a MappingEvent."""

    list_display = ("raw_text", "sample", "status", "source_file", "approved_by", "approved_at")
    list_filter = ("status",)
    search_fields = ("raw_text", "sample__code")
    readonly_fields = (
        "source_file",
        "raw_text",
        "sample",
        "status",
        "reason",
        "created_by",
        "created_at",
        "updated_at",
        "approved_by",
        "approved_at",
    )

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False


@admin.register(MappingEvent)
class MappingEventAdmin(admin.ModelAdmin):
    """Read-only: the decision history is append-only."""

    list_display = ("created_at", "target", "previous_value", "new_value", "actor")
    list_filter = ("target",)
    search_fields = ("previous_value", "new_value")
    readonly_fields = (
        "source_file",
        "mapping",
        "reading",
        "target",
        "previous_value",
        "new_value",
        "actor",
        "reason",
        "created_at",
    )

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False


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
