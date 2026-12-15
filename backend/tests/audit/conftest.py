"""Synthetic fixtures for the retention/redaction tests (020).

No real customer, phone number or laboratory file is used: every identity value
below is labelled ``SYN-`` and exists only inside the test run.
"""
from __future__ import annotations

import itertools
from datetime import timedelta

import pytest
from django.utils import timezone

from apps.accounts.roles import ROLE_ADMIN, ROLE_TECHNICAL_MANAGER
from apps.samples.models import Project, Sample
from tests.accounts.helpers import make_user
from tests.samples.helpers import make_sample

_counter = itertools.count(1)


@pytest.fixture
def admin_user(db):
    return make_user("audit_admin", role=ROLE_ADMIN)


@pytest.fixture
def request_user(db):
    return make_user("audit_requester", role=ROLE_TECHNICAL_MANAGER)


@pytest.fixture
def approve_user(db):
    return make_user("audit_approver", role=ROLE_ADMIN)


def personal_sample(*, days_old: int = 400, personal: bool = True) -> Sample:
    """One accepted sample, backdated, carrying labelled synthetic identity."""
    index = next(_counter)
    project = Project.objects.create(
        code=f"SYN-AUDIT-P{index:03d}", name="پروژه آزمایشی حسابرسی"
    )
    sample = make_sample(project=project)
    update = {"accepted_at": timezone.now() - timedelta(days=days_old)}
    if personal:
        update.update(
            bringer_name="SYN-BRINGER",
            bringer_org="SYN-ORG",
            bringer_phone="09120000000",
            client_reference=f"SYN-REF-{index:03d}",
        )
    else:
        # A record whose identity was already cleared (024 added required bringer
        # fields, so the helper's default sample has them and they are cleared here).
        update.update(bringer_name="", bringer_phone="")
    Sample.objects.filter(pk=sample.pk).update(**update)
    sample.refresh_from_db()
    return sample
