from django.contrib import admin

from .models import (
    Case,
    DeviceListExport,
    DeviceListTemplate,
    Project,
    ReceptionCounter,
    Sample,
    SampleChangeEvent,
    SampleStatusEvent,
    TestRequest,
)


@admin.register(Sample)
class SampleAdmin(admin.ModelAdmin):
    list_display = (
        "reception_number",
        "project",
        "origin",
        "client_reference",
        "jalali_date",
        "created_at",
    )
    list_filter = ("origin", "jalali_year", "jalali_month")
    search_fields = ("reception_number", "client_reference", "bringer_name")
    readonly_fields = ("reception_number", "jalali_year", "jalali_month", "accepted_at")

    @admin.display(description="تاریخ شمسی")
    def jalali_date(self, obj: Sample) -> str:
        return f"{obj.jalali_year:04d}-{obj.jalali_month:02d}"

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ReceptionCounter)
class ReceptionCounterAdmin(admin.ModelAdmin):
    list_display = ("year", "month", "last_value", "updated_at")


admin.site.register(Project)
admin.site.register(Case)
admin.site.register(SampleChangeEvent)


class _ReadOnlyAdmin(admin.ModelAdmin):
    """017: the trail is written by the services only, never by hand in the admin."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(TestRequest)
class TestRequestAdmin(_ReadOnlyAdmin):
    list_display = ("sample", "test_type", "status", "created_at")
    list_filter = ("status", "test_type")
    search_fields = ("sample__reception_number",)


@admin.register(SampleStatusEvent)
class SampleStatusEventAdmin(_ReadOnlyAdmin):
    list_display = ("sample", "from_status", "to_status", "actor", "created_at")
    list_filter = ("to_status",)


@admin.register(DeviceListTemplate)
class DeviceListTemplateAdmin(_ReadOnlyAdmin):
    list_display = ("code", "version_number", "status", "approved_by", "created_at")
    list_filter = ("status",)


@admin.register(DeviceListExport)
class DeviceListExportAdmin(_ReadOnlyAdmin):
    list_display = (
        "export_format",
        "row_count",
        "excluded_voided",
        "template",
        "created_by",
        "created_at",
    )
    list_filter = ("export_format",)
