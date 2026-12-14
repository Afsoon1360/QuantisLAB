from django.contrib import admin

from .models import AuditExport, RedactionRequest, RetentionPolicy

admin.site.register(RetentionPolicy)
admin.site.register(RedactionRequest)
admin.site.register(AuditExport)