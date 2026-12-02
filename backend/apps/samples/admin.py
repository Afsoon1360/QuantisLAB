from django.contrib import admin

from .models import Case, Project, ReceptionCounter, Sample, SampleChangeEvent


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
