"""FR-002 / FR-008 — a user with no role reaches nothing, and the refusal is recorded."""
from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import SecurityEvent

from .helpers import auth_client, make_user

pytestmark = pytest.mark.django_db

FILE_LIST_URL = "/api/imports/files"


def test_user_without_role_is_rejected_on_the_file_list(roleless_user):
    response = auth_client(roleless_user).get(FILE_LIST_URL)

    assert response.status_code == 403


def test_user_without_role_is_rejected_before_the_upload_body_is_read(roleless_user):
    response = auth_client(roleless_user).post(FILE_LIST_URL, {}, format="multipart")

    assert response.status_code == 403
    assert response.json()["detail"] != "no_file"


def test_refusal_writes_a_security_event_without_content(roleless_user):
    auth_client(roleless_user).get(FILE_LIST_URL)

    event = SecurityEvent.objects.get()
    assert event.action == SecurityEvent.Action.PERMISSION_DENIED
    assert event.actor_username == "roleless"
    assert event.resource == f"GET {FILE_LIST_URL}"
    assert event.detail["roles"] == []


def test_granting_a_role_opens_the_same_endpoint():
    user = make_user("newcomer", role=None)
    assert auth_client(user).get(FILE_LIST_URL).status_code == 403

    from .helpers import grant
    from apps.accounts.roles import ROLE_OPERATOR

    grant(user, ROLE_OPERATOR)

    assert auth_client(user).get(FILE_LIST_URL).status_code == 200


def test_anonymous_request_is_still_closed_and_not_recorded():
    response = APIClient().get(FILE_LIST_URL)

    assert response.status_code in {401, 403}
    assert SecurityEvent.objects.count() == 0
