"""Retention reporting, legal redaction and audit helpers (020)."""
from __future__ import annotations

import hashlib
from datetime import timedelta
from typing import Any

from django.db import transaction
from django.utils import timezone

from apps.accounts.services import record_security_event
from apps.samples.models import Sample

from ..models import AuditError, AuditExport, RedactionRequest, RetentionPolicy


PERSONAL_FIELDS = (
    "bringer_name",
    "bringer_org",
    "bringer_phone",
    "bringer_address",
    "bringer_landline",
    "bringer_national_id",
    "receiver_name",
    "client_reference",
)


def _as_of(value: Any = None):
    if value is None:
        return timezone.now()
    if hasattr(value, "tzinfo"):
        return value
    from django.utils.dateparse import parse_datetime, parse_date

    parsed = parse_datetime(str(value))
    if parsed is not None:
        return parsed
    parsed_date = parse_date(str(value))
    if parsed_date is not None:
        from datetime import datetime

        return timezone.make_aware(datetime.combine(parsed_date, datetime.min.time()))
    return timezone.now()


def _latest_policy(data_kind: str | None = None) -> RetentionPolicy | None:
    queryset = RetentionPolicy.objects.all()
    if data_kind:
        queryset = queryset.filter(data_kind=data_kind)
    return queryset.order_by("-created_at", "-id").first()


def eligible_samples(*, as_of=None, data_kind: str | None = None) -> list[Sample]:
    """Samples whose identity fields are older than the approved retention policy."""
    moment = _as_of(as_of)
    policy = _latest_policy(data_kind)
    if policy is None or not policy.days:
        return []
    cutoff = moment - timedelta(days=int(policy.days))
    queryset = Sample.objects.select_related("project", "case").filter(
        accepted_at__lt=cutoff
    )
    # Only rows that still carry personal data are candidates.
    has_personal = models_q_personal()
    queryset = queryset.filter(has_personal)
    return list(queryset.order_by("accepted_at", "id"))


def models_q_personal():
    from django.db import models as django_models

    q = django_models.Q()
    for field in PERSONAL_FIELDS:
        q |= django_models.Q(**{f"{field}__gt": ""})
    return q


def retention_report(*, as_of=None, data_kind: str | None = None) -> list[dict]:
    """Return a read-only list of candidate records (no data is changed)."""
    moment = _as_of(as_of)
    policy = _latest_policy(data_kind)
    if policy is None or not policy.days:
        return []
    cutoff = moment - timedelta(days=int(policy.days))
    rows = eligible_samples(as_of=moment, data_kind=data_kind)
    result = []
    for sample in rows:
        result.append(
            {
                "sample": sample,
                "sample_id": sample.pk,
                "reception_number": sample.reception_number,
                "accepted_at": sample.accepted_at,
                "data_kind": policy.data_kind,
                "policy_days": policy.days,
                "cutoff": cutoff,
                "personal_fields": [
                    field for field in PERSONAL_FIELDS if getattr(sample, field, "")
                ],
            }
        )
    return result


def request_redaction(
    *,
    sample=None,
    target=None,
    reason: str = "",
    actor=None,
    requested_by=None,
    data_kind: str | None = None,
    **kwargs,
) -> RedactionRequest:
    sample = sample if sample is not None else target
    if sample is None:
        # Allow passing sample as positional-ish via kwargs.
        sample = kwargs.get("target_sample") or kwargs.get("sample_id")
        if isinstance(sample, int):
            from apps.samples.models import Sample as SampleModel

            sample = SampleModel.objects.get(pk=sample)
    requester = actor if actor is not None else requested_by
    reason = (reason or kwargs.get("reason") or "").strip()
    if not reason:
        raise AuditError("reason_required", "دلیل حذف قانونی اجباری است.")
    # Already redacted?
    if all(not getattr(sample, field, "") for field in PERSONAL_FIELDS):
        raise AuditError("already_redacted", "قبلاً انجام شده.")
    request = RedactionRequest.objects.create(
        sample=sample,
        reason=reason[:500],
        requested_by=requester if getattr(requester, "is_authenticated", True) else None,
        status=RedactionRequest.Status.PENDING,
    )
    return request


def approve_redaction(
    *,
    request=None,
    redaction_request=None,
    redaction_id=None,
    approver=None,
    actor=None,
    confirm: bool = False,
    second_confirmation: bool = False,
    **kwargs,
) -> RedactionRequest:
    target_request = request or redaction_request
    if target_request is None and redaction_id is not None:
        target_request = RedactionRequest.objects.get(pk=redaction_id)
    if target_request is None:
        raise AuditError("request_not_found", "درخواست حذف یافت نشد.")
    approver = approver if approver is not None else actor
    if not confirm and not second_confirmation:
        raise AuditError(
            "confirmation_required", "تأیید دوم برای حذف قانونی اجباری است."
        )
    # Second eye: approver must differ from requester when both are known.
    requester_id = getattr(target_request.requested_by, "pk", None)
    approver_id = getattr(approver, "pk", None)
    if requester_id is not None and approver_id is not None and requester_id == approver_id:
        record_security_event(
            actor=approver,
            action="second_eye_rejected",
            resource=f"audit:redaction:{target_request.pk}",
            detail={"request_id": target_request.pk},
        )
        raise AuditError(
            "second_eye_rejected",
            "تأیید حذف توسط درخواست‌کنندهٔ همان درخواست مجاز نیست.",
        )
    if target_request.status not in (
        RedactionRequest.Status.PENDING,
        RedactionRequest.Status.APPROVED,
    ):
        raise AuditError("request_not_pending", "درخواست در وضعیت قابل اجرا نیست.")

    # Already redacted?
    sample = target_request.sample
    if all(not getattr(sample, field, "") for field in PERSONAL_FIELDS):
        target_request.status = RedactionRequest.Status.COMPLETED
        target_request.result = "قبلاً انجام شده."
        target_request.save(update_fields=["status", "result"])
        raise AuditError("already_redacted", "قبلاً انجام شده.")

    with transaction.atomic():
        for field in PERSONAL_FIELDS:
            setattr(sample, field, "")
        sample.save(update_fields=list(PERSONAL_FIELDS))
        target_request.status = RedactionRequest.Status.COMPLETED
        target_request.approved_by = (
            approver if getattr(approver, "is_authenticated", True) else None
        )
        target_request.approved_at = timezone.now()
        target_request.completed_at = timezone.now()
        target_request.result = "هویتی پاک شد؛ سوابق علمی حفظ شد."
        target_request.save(
            update_fields=[
                "status",
                "approved_by",
                "approved_at",
                "completed_at",
                "result",
            ]
        )
    return target_request


def redact_record(
    *,
    sample=None,
    sample_id=None,
    reason: str = "",
    requested_by=None,
    approved_by=None,
    confirm: bool = False,
    **kwargs,
) -> RedactionRequest:
    """Request and approve one redaction for two different people.

    The requester and the approver must be two distinct known users: a single
    person can never ask for and approve the same redaction.
    """
    if sample is None and sample_id is not None:
        from apps.samples.models import Sample as SampleModel

        sample = SampleModel.objects.get(pk=sample_id)
    if sample is None:
        raise AuditError("sample_required", "نمونهٔ هدف مشخص نیست.")
    if not confirm:
        raise AuditError(
            "confirmation_required", "اجرای حذف بدون --confirm مجاز نیست."
        )
    if requested_by is None:
        raise AuditError("requester_required", "درخواست‌کنندهٔ حذف مشخص نیست.")
    if approved_by is None:
        raise AuditError("approver_required", "تأییدکنندهٔ دوم حذف مشخص نیست.")
    try:
        request = request_redaction(sample=sample, reason=reason, actor=requested_by)
    except AuditError as exc:
        if exc.code == "already_redacted":
            raise
        # If a pending request already exists, reuse it.
        existing = RedactionRequest.objects.filter(
            sample=sample, status=RedactionRequest.Status.PENDING
        ).order_by("-requested_at").first()
        if existing is not None:
            request = existing
        else:
            raise
    return approve_redaction(
        request=request, approver=approved_by, confirm=True
    )


def build_audit_export(
    *,
    actor=None,
    from_date=None,
    to_date=None,
    event_type: str = "",
    filters: dict | None = None,
) -> tuple[bytes, AuditExport]:
    """Build a CSV of audit/auth/security events and record the export."""
    import csv
    import io

    from apps.accounts.models import AuthEvent, RoleAssignmentEvent, SecurityEvent
    from apps.imports.models import AuditEvent as ImportAuditEvent
    from apps.samples.models import SampleChangeEvent, SampleStatusEvent

    moment_from = _as_of(from_date) if from_date else None
    moment_to = _as_of(to_date) if to_date else None

    rows: list[dict] = []

    def add(created_at, actor_name, action, resource, detail):
        if moment_from is not None and created_at < moment_from:
            return
        if moment_to is not None and created_at > moment_to:
            return
        rows.append(
            {
                "created_at": created_at,
                "actor": actor_name,
                "action": action,
                "resource": resource,
                "detail": detail,
            }
        )

    for event in ImportAuditEvent.objects.all().order_by("-created_at")[:5000]:
        add(
            event.created_at,
            getattr(event.actor, "username", "") or "",
            event.action,
            f"file:{event.file_sha256[:12]}",
            str(event.details or {}),
        )
    for event in AuthEvent.objects.all().order_by("-created_at")[:5000]:
        add(
            event.created_at,
            event.username or "",
            event.action,
            "auth",
            f"ip={event.ip_address}",
        )
    for event in SecurityEvent.objects.all().order_by("-created_at")[:5000]:
        add(
            event.created_at,
            event.actor_username or "",
            event.action,
            event.resource,
            str(event.detail or {}),
        )
    for event in RoleAssignmentEvent.objects.all().order_by("-created_at")[:5000]:
        add(
            event.created_at,
            event.actor_username or "",
            f"{event.action}:{event.role}",
            f"user:{event.target_username}",
            event.reason,
        )
    for event in SampleStatusEvent.objects.all().order_by("-created_at")[:5000]:
        add(
            event.created_at,
            getattr(event.actor, "username", "") or "",
            f"status:{event.from_status}->{event.to_status}",
            f"sample:{event.sample_id}",
            event.reason,
        )
    for event in SampleChangeEvent.objects.all().order_by("-created_at")[:5000]:
        add(
            event.created_at,
            getattr(event.actor, "username", "") or "",
            event.action,
            f"sample:{event.sample_id}",
            str(event.detail or {}),
        )
    for event in RedactionRequest.objects.all().order_by("-requested_at")[:5000]:
        add(
            event.requested_at,
            getattr(event.requested_by, "username", "") or "",
            f"redaction:{event.status}",
            f"sample:{event.sample_id}",
            event.reason,
        )

    # Filter by event_type if provided.
    if event_type:
        rows = [row for row in rows if event_type in row["action"]]

    rows.sort(key=lambda row: row["created_at"], reverse=True)

    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(["created_at", "actor", "action", "resource", "detail"])
    for row in rows:
        writer.writerow(
            [
                row["created_at"].isoformat() if row["created_at"] else "",
                row["actor"],
                row["action"],
                row["resource"],
                row["detail"],
            ]
        )
    content = buffer.getvalue().encode("utf-8-sig")
    digest = hashlib.sha256(content).hexdigest()
    stamp = timezone.now().strftime("%Y%m%d-%H%M%S")
    filename = f"audit-export-{stamp}.csv"
    export = AuditExport.objects.create(
        from_date=moment_from,
        to_date=moment_to,
        event_type=event_type,
        filters=dict(filters or {}),
        row_count=len(rows),
        file_name=filename,
        file_sha256=digest,
        created_by=actor if getattr(actor, "is_authenticated", True) else None,
    )
    return content, export


__all__ = [
    "AuditError",
    "PERSONAL_FIELDS",
    "approve_redaction",
    "build_audit_export",
    "eligible_samples",
    "redact_record",
    "request_redaction",
    "retention_report",
]