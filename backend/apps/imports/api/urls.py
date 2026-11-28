from django.urls import path

from .views import ImportFilePreviewView, ImportFileUploadView

urlpatterns = [
    path("files", ImportFileUploadView.as_view(), name="imports-file-upload"),
    path("files/<int:pk>/preview", ImportFilePreviewView.as_view(), name="imports-file-preview"),
]
