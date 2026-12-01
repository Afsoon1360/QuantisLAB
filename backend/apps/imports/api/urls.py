from django.urls import path

from .files import ImportFileStatusHistoryView
from .mapping import (
    FileIdentifiersView,
    FileMappingApproveView,
    FileMappingCreateView,
    ReadingKindView,
)
from .preview import ImportFilePreviewView
from .upload import ImportFileUploadView

urlpatterns = [
    path("files", ImportFileUploadView.as_view(), name="imports-file-upload"),
    path("files/<int:pk>/preview", ImportFilePreviewView.as_view(), name="imports-file-preview"),
    path(
        "files/<int:pk>/status-history",
        ImportFileStatusHistoryView.as_view(),
        name="imports-file-status-history",
    ),
    path("files/<int:pk>/identifiers", FileIdentifiersView.as_view(), name="imports-file-identifiers"),
    path(
        "files/<int:pk>/mappings",
        FileMappingCreateView.as_view(),
        name="imports-file-mapping-create",
    ),
    path(
        "files/<int:pk>/mappings/<int:mapping_id>/approve",
        FileMappingApproveView.as_view(),
        name="imports-file-mapping-approve",
    ),
    path(
        "files/<int:pk>/readings/<int:reading_id>/kind",
        ReadingKindView.as_view(),
        name="imports-reading-kind",
    ),
]
