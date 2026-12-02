from django.urls import path

from .views import ProjectCreate, ProjectList, SampleListCreate, SampleOriginChange

urlpatterns = [
    path("samples/", SampleListCreate.as_view(), name="samples"),
    path("samples/<int:pk>/origin/", SampleOriginChange.as_view(), name="sample-origin"),
    path("projects/", ProjectList.as_view(), name="projects"),
    path("projects/create/", ProjectCreate.as_view(), name="project-create"),
]
