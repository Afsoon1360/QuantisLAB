from django.urls import path

from .dashboard import (
    DashboardPendingView,
    DashboardSummaryView,
    QcEvaluationListView,
    QcTrendView,
)
from .operations_dashboard import (
    DataQualityDashboardView,
    InstrumentsDashboardView,
    ManagementDashboardView,
    ReceptionDashboardView,
    ReportsDashboardView,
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
    path("reception/", ReceptionDashboardView.as_view(), name="dashboard-reception"),
    path("management/", ManagementDashboardView.as_view(), name="dashboard-management"),
    path("instruments/", InstrumentsDashboardView.as_view(), name="dashboard-instruments"),
    path("reports/", ReportsDashboardView.as_view(), name="dashboard-reports"),
    path(
        "data-quality/",
        DataQualityDashboardView.as_view(),
        name="dashboard-data-quality",
    ),
]
