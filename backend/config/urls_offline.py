"""Offline URL configuration used only with ``config.settings_offline``.

This is the *expected* wiring of the imports API. It exists so the API can be
exercised while ``config/urls.py`` is not writable by the build account; once the
project root URLConf includes ``api/imports/`` this module can be deleted.
"""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("apps.accounts.api.auth_urls")),
    path("api/accounts/", include("apps.accounts.api.urls")),
    path("api/imports/", include("apps.imports.api.urls")),
    path("api/rules/", include("apps.rules.api.urls")),
    path("api/reporting/", include("apps.reporting.api.urls")),
    path("api/samples/", include("apps.samples.api.urls")),
    path("api/lab/", include("apps.labconfig.api.urls")),
    path("api/audit/", include("apps.audit.api.urls")),
]
