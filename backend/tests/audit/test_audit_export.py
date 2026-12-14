"""020 US3 — audit export: admin-only CSV with a recorded hash."""
from __future__ import annotations

import hashlib

import pytest
from rest_framework.test import APIClient

from apps.accounts.services import record_security_event
from apps.audit.models import AuditExport
from tests.accounts.helpers import auth_client

pytestmark = pytest.mark.django_db

EXPORT_URL = "/api/audit/export/"


def test_admin_receives_csv_and_the_export_is_recorded(admin_user):
    record_security_event(
        actor=admin_user, action="permission_denied", resource="test:synthetic"
    )

    response = auth_client(admin_user).get(EXPORT_URL)

    assert response.status_code == 200
    assert response["Content-Type"].startswith("text/csv")
    body = response.content
    assert b"created_at,actor,action,resource,detail" in body
    assert b"permission_denied" in body
    digest = hashlib.sha256(body).hexdigest()
    assert response["X-Audit-Sha256"] == digest
    export = AuditExport.objects.get()
    assert export.file_sha256 == digest
    assert export.row_count == int(response["X-Audit-Rows"])
    assert export.created_by_id == admin_user.pk


def test_export_is_refused_for_non_admin_and_anonymous(admin_user, request_user):
    record_security_event(actor=admin_user, action="permission_denied", resource="x")

    assert auth_client(request_user).get(EXPORT_URL).status_code == 403
    assert APIClient().get(EXPORT_URL).status_code in (401, 403)
    assert AuditExport.objects.count() == 0
