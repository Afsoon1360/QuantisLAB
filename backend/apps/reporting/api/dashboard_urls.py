from django.urls import path

from .dashboard import (
    DashboardPendingView,
    DashboardSummaryView,
    QcEvaluationListView,
    QcTrendView,
)

urlpatterns = [
    path("summary/", DashboardSummaryView.as_view(), name="dashboard-summary"),
    path("pending/", DashboardPendingView.as_view(), name="dashboard-pending"),
    path("qc-trend/", QcTrendView.as_view(), name="dashboard-qc-trend"),
    path(
        "qc-evaluations/",
        QcEvaluationListView.as_view(),
        name="dashboard-qc-evaluations",
    ),
]
