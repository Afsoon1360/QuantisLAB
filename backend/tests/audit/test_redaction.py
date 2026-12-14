"""020 US2 — legal redaction: second eye, preserved science, recorded event."""
from __future__ import annotations

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.accounts.models import SecurityEvent
from apps.audit.models import AuditError, RedactionRequest
from apps.samples.models import Sample
from apps.audit.services.retention import (
    approve_redaction,
    redact_record,
    request_redaction,
)

from .conftest import personal_sample

pytestmark = pytest.mark.django_db

IDENTITY = ("bringer_name", "bringer_org", "bringer_phone", "client_reference")


def test_redaction_without_second_confirmation_is_refused(request_user, approve_user):
    sample = personal_sample()
    request = request_redaction(sample=sample, reason="درخواست آزمایشی", actor=request_user)

    with pytest.raises(AuditError) as excinfo:
        approve_redaction(request=request, approver=approve_user)

    assert excinfo.value.code == "confirmation_required"
    sample.refresh_from_db()
    assert sample.bringer_name == "SYN-BRINGER"
    request.refresh_from_db()
    assert request.status == RedactionRequest.Status.PENDING


def test_approval_by_the_requester_is_refused(request_user):
    sample = personal_sample()
    request = request_redaction(sample=sample, reason="درخواست آزمایشی", actor=request_user)

    with pytest.raises(AuditError) as excinfo:
        approve_redaction(request=request, approver=request_user, confirm=True)

    assert excinfo.value.code == "second_eye_rejected"
    sample.refresh_from_db()
    assert sample.bringer_name == "SYN-BRINGER"
    assert SecurityEvent.objects.filter(action="second_eye_rejected").exists()


def test_redaction_clears_identity_and_keeps_the_scientific_record(
    request_user, approve_user
):
    sample = personal_sample()
    before = Sample.objects.filter(pk=sample.pk).values().get()
    request = request_redaction(sample=sample, reason="درخواست آزمایشی", actor=request_user)

    done = approve_redaction(request=request, approver=approve_user, confirm=True)

    sample.refresh_from_db()
    for field in IDENTITY:
        assert getattr(sample, field) == ""
    # Scientific identity and status stay exactly as they were.
    assert sample.reception_number == before["reception_number"]
    assert sample.status == before["status"]
    assert sample.accepted_at == before["accepted_at"]
    assert sample.project_id == before["project_id"]
    # The event itself is kept, with requester, approver, reason and time.
    assert done.status == RedactionRequest.Status.COMPLETED
    assert done.requested_by_id == request_user.pk
    assert done.approved_by_id == approve_user.pk
    assert done.reason == "درخواست آزمایشی"
    assert done.completed_at is not None


def test_repeated_redaction_is_refused(request_user, approve_user):
    sample = personal_sample()
    redact_record(
        sample=sample,
        reason="درخواست آزمایشی",
        requested_by=request_user,
        approved_by=approve_user,
        confirm=True,
    )

    with pytest.raises(AuditError) as excinfo:
        request_redaction(sample=sample, reason="تکرار آزمایشی", actor=request_user)

    assert excinfo.value.code == "already_redacted"


def test_reason_is_required(request_user):
    sample = personal_sample()

    with pytest.raises(AuditError) as excinfo:
        request_redaction(sample=sample, reason="   ", actor=request_user)

    assert excinfo.value.code == "reason_required"
    assert not RedactionRequest.objects.exists()


def test_service_refuses_missing_requester_or_approver(request_user):
    sample = personal_sample()

    with pytest.raises(AuditError) as excinfo:
        redact_record(sample=sample, reason="درخواست آزمایشی", confirm=True)
    assert excinfo.value.code == "requester_required"

    with pytest.raises(AuditError) as excinfo:
        redact_record(
            sample=sample, reason="درخواست آزمایشی", requested_by=request_user, confirm=True
        )
    assert excinfo.value.code == "approver_required"


def test_command_needs_confirm_and_two_different_people(request_user, approve_user):
    sample = personal_sample()

    with pytest.raises(CommandError):
        call_command("redact_record", str(sample.pk), "--reason", "درخواست آزمایشی")

    with pytest.raises(CommandError):
        call_command(
            "redact_record",
            str(sample.pk),
            "--reason",
            "درخواست آزمایشی",
            "--confirm",
            "--requested-by",
            request_user.username,
            "--approved-by",
            request_user.username,
        )
    sample.refresh_from_db()
    assert sample.bringer_name == "SYN-BRINGER"

    call_command(
        "redact_record",
        str(sample.pk),
        "--reason",
        "درخواست آزمایشی",
        "--confirm",
        "--requested-by",
        request_user.username,
        "--approved-by",
        approve_user.username,
    )
    sample.refresh_from_db()
    assert sample.bringer_name == ""
