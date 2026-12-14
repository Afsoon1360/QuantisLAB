from django.urls import path

from .audit_export import AuditExport, RetentionReport

urlpatterns = [
    path("retention/report/", RetentionReport.as_view(), name="audit-retention-report"),
    path("export/", AuditExport.as_view(), name="audit-export"),
]