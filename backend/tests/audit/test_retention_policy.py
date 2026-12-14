"""020 US1 — retention policy, eligible list and read-only report."""
from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from apps.audit.models import RetentionPolicy
from apps.audit.services.retention import eligible_samples, retention_report
from apps.samples.models import Sample
from tests.accounts.helpers import auth_client

from .conftest import personal_sample

pytestmark = pytest.mark.django_db

REPORT_URL = "/api/audit/retention/report/"


def _snapshot(sample: Sample) -> dict:
    return Sample.objects.filter(pk=sample.pk).values().get()


def test_without_policy_no_record_is_eligible():
    personal_sample(days_old=4000)

    assert eligible_samples() == []
    assert retention_report() == []


def test_policy_without_days_keeps_everything_undefined():
    RetentionPolicy.objects.create(data_kind="sample_identity", days=None)
    personal_sample(days_old=4000)

    assert eligible_samples() == []


def test_short_policy_lists_only_the_old_records():
    RetentionPolicy.objects.create(data_kind="sample_identity", days=90)
    old = personal_sample(days_old=400)
    fresh = personal_sample(days_old=10)

    eligible = eligible_samples(data_kind="sample_identity")

    assert [sample.pk for sample in eligible] == [old.pk]
    assert fresh.pk not in [sample.pk for sample in eligible]


def test_record_without_identity_is_never_a_candidate():
    RetentionPolicy.objects.create(data_kind="sample_identity", days=1)
    personal_sample(days_old=400, personal=False)

    assert eligible_samples() == []


def test_report_changes_no_data():
    RetentionPolicy.objects.create(data_kind="sample_identity", days=30)
    sample = personal_sample(days_old=400)
    before = _snapshot(sample)

    rows = retention_report(data_kind="sample_identity")

    assert len(rows) == 1
    assert rows[0]["personal_fields"] == [
        "bringer_name",
        "bringer_org",
        "bringer_phone",
        "client_reference",
    ]
    assert _snapshot(sample) == before
    assert RetentionPolicy.objects.count() == 1


def test_report_endpoint_is_admin_only(admin_user, request_user):
    RetentionPolicy.objects.create(data_kind="sample_identity", days=30)
    personal_sample(days_old=400)

    admin_response = auth_client(admin_user).get(REPORT_URL)
    assert admin_response.status_code == 200
    assert admin_response.json()["count"] == 1

    assert auth_client(request_user).get(REPORT_URL).status_code == 403
    assert APIClient().get(REPORT_URL).status_code in (401, 403)
