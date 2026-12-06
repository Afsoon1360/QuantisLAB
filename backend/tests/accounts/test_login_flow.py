"""011 US1 — session sign-in, sign-out, CSRF and the 401 contract.

Users are synthetic throw-away accounts; no real laboratory identity is created here.
"""
from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import AuthEvent

from .helpers import TEST_PASSWORD, make_user

pytestmark = pytest.mark.django_db

LOGIN_URL = "/api/auth/login/"
LOGOUT_URL = "/api/auth/logout/"
CSRF_URL = "/api/auth/csrf/"
ME_URL = "/api/accounts/me"


def _csrf_client() -> tuple[APIClient, str]:
    client = APIClient(enforce_csrf_checks=True)
    token = client.get(CSRF_URL).json()["csrfToken"]
    return client, token


def test_anonymous_api_answers_401_json():
    """FR-002: an API call without a session is 401 with a JSON body."""
    response = APIClient().get(ME_URL)

    assert response.status_code == 401
    assert response["Content-Type"].startswith("application/json")
    assert response.json().get("detail")


def test_csrf_endpoint_returns_a_token_and_sets_the_cookie():
    client = APIClient()

    response = client.get(CSRF_URL)

    assert response.status_code == 200
    assert response.json()["csrfToken"]
    assert "csrftoken" in response.cookies


def test_login_without_csrf_token_is_refused_and_changes_nothing(operator_user):
    """FR-001 / T007: a POST without the double-submit token is 403, no session."""
    client = APIClient(enforce_csrf_checks=True)
    client.get(CSRF_URL)  # cookie exists, but the header is deliberately omitted

    response = client.post(
        LOGIN_URL,
        {"username": operator_user.username, "password": TEST_PASSWORD},
        format="json",
    )

    assert response.status_code == 403
    assert not AuthEvent.objects.exists()
    assert client.get(ME_URL).status_code == 401


def test_successful_login_opens_a_session_and_records_an_event(operator_user):
    client, token = _csrf_client()

    response = client.post(
        LOGIN_URL,
        {"username": operator_user.username, "password": TEST_PASSWORD},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )

    assert response.status_code == 200
    assert response.json()["user"]["roles"] == ["operator"]
    assert response.json()["csrfToken"]

    me = client.get(ME_URL)
    assert me.status_code == 200
    assert me.json()["username"] == operator_user.username

    event = AuthEvent.objects.get(action=AuthEvent.Action.LOGIN_SUCCEEDED)
    assert event.user_id == operator_user.pk
    assert event.username == operator_user.username


def test_failed_login_is_neutral_and_recorded_without_a_password(operator_user):
    client, token = _csrf_client()

    response = client.post(
        LOGIN_URL,
        {"username": operator_user.username, "password": "wrong-password"},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_credentials"
    assert "wrong-password" not in response.content.decode()

    event = AuthEvent.objects.get(action=AuthEvent.Action.LOGIN_FAILED)
    assert event.username == operator_user.username
    assert event.user_id is None
    # No field of the trace can hold a secret.
    assert not any("password" in field.name for field in AuthEvent._meta.fields)
    assert client.get(ME_URL).status_code == 401


def test_inactive_account_is_named_and_recorded():
    """Edge case: an inactive account gets its own message, still without a session."""
    inactive = make_user(
        "inactive1", role=None, is_active=False, password=TEST_PASSWORD
    )
    client, token = _csrf_client()

    response = client.post(
        LOGIN_URL,
        {"username": inactive.username, "password": TEST_PASSWORD},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )

    assert response.status_code == 403
    assert response.json()["code"] == "inactive_account"
    assert AuthEvent.objects.filter(
        action=AuthEvent.Action.LOGIN_FAILED, user=inactive
    ).exists()
    assert client.get(ME_URL).status_code == 401


def test_logout_ends_the_session_and_records_it(operator_user):
    client, token = _csrf_client()
    login = client.post(
        LOGIN_URL,
        {"username": operator_user.username, "password": TEST_PASSWORD},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )
    # Signing in rotates the CSRF token, so the fresh one is used for the sign-out.
    token = client.get(CSRF_URL).json()["csrfToken"]

    response = client.post(LOGOUT_URL, HTTP_X_CSRFTOKEN=token)

    assert response.status_code == 204
    assert client.get(ME_URL).status_code == 401
    assert AuthEvent.objects.filter(action=AuthEvent.Action.LOGOUT).exists()
    assert login.status_code == 200


def test_logout_requires_a_session_and_the_csrf_token(operator_user):
    anonymous = APIClient()
    assert anonymous.post(LOGOUT_URL).status_code == 401

    client, token = _csrf_client()
    client.post(
        LOGIN_URL,
        {"username": operator_user.username, "password": TEST_PASSWORD},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )
    # The session is valid, but the request carries no CSRF header.
    assert client.post(LOGOUT_URL).status_code == 403
    assert client.get(ME_URL).status_code == 200
