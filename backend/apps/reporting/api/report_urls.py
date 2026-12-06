from django.urls import path

from .reports import ReportCollectionView
from .views import ReportDownload

urlpatterns = [
    path("", ReportCollectionView.as_view(), name="report-collection"),
    path("<int:pk>/download/", ReportDownload.as_view(), name="report-file-download"),
]
