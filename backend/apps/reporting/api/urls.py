from django.urls import path

from .views import (
    ReportCreate,
    ReportDownload,
    ReportList,
    ReportPreview,
    ResultSetList,
    ResultVersionApprove,
    ResultVersionList,
)

urlpatterns = [
    path("results/<int:pk>/versions/", ResultVersionList.as_view(), name="result-versions"),
    path(
        "results/<int:pk>/versions/<int:version_no>/approve/",
        ResultVersionApprove.as_view(),
        name="result-version-approve",
    ),
    path("result-sets/", ResultSetList.as_view(), name="result-sets"),
    path("reports/", ReportList.as_view(), name="reports"),
    path("reports/create/", ReportCreate.as_view(), name="report-create"),
    path("result-sets/<int:pk>/preview/", ReportPreview.as_view(), name="report-preview"),
    path("reports/<int:pk>/download/", ReportDownload.as_view(), name="report-download"),
]
