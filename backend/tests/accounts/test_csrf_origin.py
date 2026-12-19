"""The local Vite proxy origin must pass Django's CSRF Origin check; others must not."""
from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from .helpers import TEST_PASSWORD

pytestmark = pytest.mark.django_db

LOGIN_URL = "/api/auth/login/"
CSRF_URL = "/api/auth/csrf/"


def _csrf_client() -> tuple[APIClient, str]:
    client = APIClient(enforce_csrf_checks=True)
    token = client.get(CSRF_URL).json()["csrfToken"]
    return client, token


def test_login_accepts_local_vite_origin(operator_user):
    client, token = _csrf_client()
    response = client.post(
        LOGIN_URL,
        {"username": operator_user.username, "password": TEST_PASSWORD},
        format="json",
        HTTP_X_CSRFTOKEN=token,
        HTTP_ORIGIN="http://127.0.0.1:5173",
    )
    assert response.status_code == 200


def test_login_refuses_an_untrusted_origin(operator_user):
    client, token = _csrf_client()
    response = client.post(
        LOGIN_URL,
        {"username": operator_user.username, "password": TEST_PASSWORD},
        format="json",
        HTTP_X_CSRFTOKEN=token,
        HTTP_ORIGIN="http://evil.example",
    )
    assert response.status_code == 403
