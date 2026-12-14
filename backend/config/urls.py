"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('apps.accounts.api.auth_urls')),
    path('api/accounts/', include('apps.accounts.api.urls')),
    path('api/imports/', include('apps.imports.api.urls')),
    path('api/rules/', include('apps.rules.api.urls')),
    path('api/reporting/', include('apps.reporting.api.urls')),
    # 014: the dashboard and the report collection keep their own prefixes.
    path('api/dashboard/', include('apps.reporting.api.dashboard_urls')),
    path('api/reports/', include('apps.reporting.api.report_urls')),
    path('api/samples/', include('apps.samples.api.urls')),
    path('api/lab/', include('apps.labconfig.api.urls')),
    path('api/retest/', include('apps.retest.api.urls')),
    path('api/audit/', include('apps.audit.api.urls')),
]
