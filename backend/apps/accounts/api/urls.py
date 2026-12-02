from django.urls import path

from .views import MeView, UserListView, UserRoleView

urlpatterns = [
    path("me", MeView.as_view(), name="accounts-me"),
    path("users", UserListView.as_view(), name="accounts-user-list"),
    path("users/<int:pk>/roles", UserRoleView.as_view(), name="accounts-user-roles"),
]
