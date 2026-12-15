"""025 — the reception access group works only with samples (spec §11)."""
from __future__ import annotations

import pytest
from django.contrib.auth.models import Group

from apps.accounts.roles import (
    CAPABILITY_SAMPLES_DEVICE_LIST,
    CAPABILITY_SAMPLES_RECEIVE,
    CAPABILITY_SAMPLES_VIEW,
    ROLE_RECEPTION,
    capabilities_for_user,
)
from tests.accounts.helpers import auth_client, make_user
from tests.samples.helpers import make_project, make_sample

pytestmark = pytest.mark.django_db


def test_reception_group_is_seeded_and_has_only_sample_capabilities():
    assert Group.objects.filter(name=ROLE_RECEPTION).exists()
    user = make_user("rec-cap", role=ROLE_RECEPTION)

    assert capabilities_for_user(user) == {
        CAPABILITY_SAMPLES_VIEW,
        CAPABILITY_SAMPLES_RECEIVE,
        CAPABILITY_SAMPLES_DEVICE_LIST,
    }


def test_reception_can_list_and_create_samples():
    project = make_project("SYN-REC")
    make_sample(project=project)
    user = make_user("rec-list", role=ROLE_RECEPTION)

    listed = auth_client(user).get("/api/samples/samples/")
    created = auth_client(user).post(
        "/api/samples/samples/",
        {
            "project": project.pk,
            "origin": "external",
            "bringer_name": "SYN-BRINGER",
            "bringer_phone": "09120000000",
        },
        format="json",
    )

    assert listed.status_code == 200
    assert created.status_code == 201
    assert created.json()["reception_number"]


def test_reception_can_issue_the_device_list():
    make_sample(project=make_project("SYN-RECD"))
    user = make_user("rec-device", role=ROLE_RECEPTION)

    response = auth_client(user).get("/api/samples/samples/device-list/?file_format=csv")

    assert response.status_code == 200


def test_reception_cannot_read_raw_files_or_approve_rules():
    user = make_user("rec-deny", role=ROLE_RECEPTION)

    files = auth_client(user).get("/api/imports/files")
    rules = auth_client(user).post(
        "/api/rules/qc/1/approve", {"note": "test"}, format="json"
    )

    assert files.status_code == 403
    assert rules.status_code == 403


def test_reception_cannot_approve_the_device_list_template():
    user = make_user("rec-template", role=ROLE_RECEPTION)

    response = auth_client(user).post(
        "/api/samples/samples/device-list/templates/1/approve/", {}, format="json"
    )

    assert response.status_code == 403


def test_laboratory_role_keeps_sample_access():
    project = make_project("SYN-OPE")
    make_sample(project=project)
    operator = make_user("rec-op", role="operator")

    response = auth_client(operator).get("/api/samples/samples/")

    assert response.status_code == 200
