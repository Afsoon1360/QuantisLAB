from django.urls import path

from .pdf import PdfDownload, PdfReportView
from .review import BulkApproveView, ResultChangeView, RunResultsView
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
    # 013: run review surface and bulk approval (route lives with the other result
    # endpoints; the run itself is created in app 010 under /api/lab/runs/).
    path("runs/<int:pk>/results/", RunResultsView.as_view(), name="run-results"),
    path(
        "results/bulk-approve/",
        BulkApproveView.as_view(),
        name="result-bulk-approve",
    ),
    path(
        "results/<int:pk>/review/",
        ResultChangeView.as_view(),
        name="result-review",
    ),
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
    # 021: official Persian PDF of an issued version; the download is a second route
    # so the file never leaves the private directory without an event row.
    path("reports/<int:pk>/pdf/", PdfReportView.as_view(), name="report-pdf"),
    path("reports/pdf/<int:pk>/download/", PdfDownload.as_view(), name="report-pdf-download"),
]
