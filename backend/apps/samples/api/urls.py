from django.urls import path

from .device_list import (
    DeviceListDownload,
    DeviceListExportList,
    DeviceListTemplateApprove,
    DeviceListTemplateList,
    SampleLabel,
)
from .requests import SampleStatusChange, SampleVoid, TestRequestListCreate
from .search import CaseDetail, SampleCase, SampleDetail, SampleSearch, TestTypeOptions
from .views import ProjectCreate, ProjectList, SampleListCreate, SampleOriginChange

urlpatterns = [
    path("samples/", SampleListCreate.as_view(), name="samples"),
    # 017: search and the fixed sample routes come before the generic detail route.
    path("samples/search/", SampleSearch.as_view(), name="sample-search"),
    # 018: the fixed device-list routes come before the generic detail route.
    path(
        "samples/device-list/",
        DeviceListDownload.as_view(),
        name="sample-device-list",
    ),
    path(
        "samples/device-list/templates/",
        DeviceListTemplateList.as_view(),
        name="device-list-templates",
    ),
    path(
        "samples/device-list/templates/<int:pk>/approve/",
        DeviceListTemplateApprove.as_view(),
        name="device-list-template-approve",
    ),
    path(
        "samples/device-list/exports/",
        DeviceListExportList.as_view(),
        name="device-list-exports",
    ),
    path("samples/<int:pk>/label.svg", SampleLabel.as_view(), name="sample-label"),
    path("samples/<int:pk>/", SampleDetail.as_view(), name="sample-detail"),
    path(
        "samples/<int:pk>/requests/",
        TestRequestListCreate.as_view(),
        name="sample-requests",
    ),
    path(
        "samples/<int:pk>/status/",
        SampleStatusChange.as_view(),
        name="sample-status",
    ),
    path("samples/<int:pk>/void/", SampleVoid.as_view(), name="sample-void"),
    path("samples/<int:pk>/case/", SampleCase.as_view(), name="sample-case"),
    path("samples/<int:pk>/origin/", SampleOriginChange.as_view(), name="sample-origin"),
    path("cases/<int:pk>/", CaseDetail.as_view(), name="case-detail"),
    path("test-types/", TestTypeOptions.as_view(), name="sample-test-types"),
    path("projects/", ProjectList.as_view(), name="projects"),
    path("projects/create/", ProjectCreate.as_view(), name="project-create"),
]
