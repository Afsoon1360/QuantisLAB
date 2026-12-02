from django.contrib import admin

from .models import (
    Element,
    Instrument,
    InstrumentRun,
    Matrix,
    MethodElement,
    SettingsChangeEvent,
    TestType,
    Unit,
)


@admin.register(Instrument)
class InstrumentAdmin(admin.ModelAdmin):
    list_display = ("name", "model", "is_active", "has_tested_importer")
    list_filter = ("is_active", "has_tested_importer")

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(InstrumentRun)
class InstrumentRunAdmin(admin.ModelAdmin):
    list_display = ("instrument", "test_type", "run_at", "status", "method_version")
    list_filter = ("status", "instrument")

    def has_delete_permission(self, request, obj=None):
        return False


admin.site.register(TestType)
admin.site.register(Element)
admin.site.register(Unit)
admin.site.register(Matrix)
admin.site.register(MethodElement)
admin.site.register(SettingsChangeEvent)
