from django.urls import path

from .views import (
    CycleCloseView,
    CycleDetailView,
    CycleListView,
    DilutionCreateView,
    RetestReadingCreateView,
    RetestRequestCreateView,
    SelectionCreateView,
)

urlpatterns = [
    path("cycles", CycleListView.as_view(), name="retest-cycle-list"),
    # The fixed "close" path comes before the generic detail route.
    path("cycles/<int:pk>/close", CycleCloseView.as_view(), name="retest-cycle-close"),
    path("cycles/<int:pk>", CycleDetailView.as_view(), name="retest-cycle-detail"),
    path("dilutions", DilutionCreateView.as_view(), name="retest-dilution-create"),
    path("requests", RetestRequestCreateView.as_view(), name="retest-request-create"),
    path("readings", RetestReadingCreateView.as_view(), name="retest-reading-create"),
    path("select", SelectionCreateView.as_view(), name="retest-select"),
]
