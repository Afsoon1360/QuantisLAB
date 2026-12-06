"""URLs for the session endpoints, mounted under ``api/auth/`` by the project."""
from django.urls import path

from .auth import CsrfView, LoginView, LogoutView

urlpatterns = [
    path("csrf/", CsrfView.as_view(), name="auth-csrf"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
]
