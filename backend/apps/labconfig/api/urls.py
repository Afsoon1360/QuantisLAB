from django.urls import path

from .views import (
    ImporterTested,
    InstrumentList,
    MethodElements,
    RunAssignMethod,
    RunFiles,
    RunList,
    TestTypeList,
)

urlpatterns = [
    path("instruments/", InstrumentList.as_view(), name="instruments"),
    path(
        "instruments/<int:pk>/importer-tested/",
        ImporterTested.as_view(),
        name="instrument-importer-tested",
    ),
    path("test-types/", TestTypeList.as_view(), name="test-types"),
    path("runs/", RunList.as_view(), name="runs"),
    path("runs/<int:pk>/files/", RunFiles.as_view(), name="run-files"),
    path("runs/<int:pk>/method/", RunAssignMethod.as_view(), name="run-method"),
    path(
        "methods/<int:pk>/elements/", MethodElements.as_view(), name="method-elements"
    ),
]
