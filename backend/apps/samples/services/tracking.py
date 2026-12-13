"""Sample tracking, test requests and case view (017).

Rules enforced here, not in the UI:

* a status step follows the fixed map below; a backward step from ``reported`` needs
  the special permission and a reason, everything else is refused (FR-002, FR-003);
* every accepted step writes an append-only ``SampleStatusEvent`` with actor, time and
  reason, so the trail can be read without guessing (constitution §7);
* a request element must exist in the named method version, or in the active element
  registry when no method is named (FR-008);
* an identical request is refused unless the caller confirms it explicitly;
* a sample is never deleted: ``void`` keeps the row and its history (FR-007).
"""
from __future__ import annotations

from typing import Any, Iterable

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.imports.models import SampleIdMapping
from apps.labconfig.models import Element, TestType
from apps.rules.models import MethodVersion

from ..models import Case, Sample, SampleError, SampleStatusEvent, TestRequest

#: The one forward path of a sample. ``voided`` is reachable from any open step.
STATUS_FLOW: dict[str, tuple[str, ...]] = {
    Sample.Status.ACCEPTED: (Sample.Status.QUEUED, Sample.Status.VOIDED),
    Sample.Status.QUEUED: (Sample.Status.RESULTED, Sample.Status.VOIDED),
    Sample.Status.RESULTED: (Sample.Status.REVIEWED, Sample.Status.VOIDED),
    Sample.Status.REVIEWED: (Sample.Status.REPORTED, Sample.Status.VOIDED),
    Sample.Status.REPORTED: (),
    Sample.Status.VOIDED: (),
}

#: Backward steps that need the scientific role and a stated reason.
BACKWARD_FLOW: dict[str, tuple[str, ...]] = {
    Sample.Status.REPORTED: (Sample.Status.REVIEWED,),
}

STATUS_LABELS = dict(Sample.Status.choices)


def _actor(user: Any):
    return user if getattr(user, "is_authenticated", False) else None


def _allowed_elements(
    *, method_version: MethodVersion | None
) -> tuple[set[str], set[str]]:
    """Return (allowed symbols, method symbols) for the element check."""
    if method_version is not None:
        method_symbols = set(
            method_version.elements.values_list("element__symbol", flat=True)
        )
        return method_symbols, method_symbols
    registry = set(
        Element.objects.filter(is_active=True).values_list("symbol", flat=True)
    )
    return registry, set()


def normalize_elements(elements: Iterable[str] | None) -> list[str]:
    seen: list[str] = []
    for raw in elements or []:
        symbol = str(raw).strip()
        if symbol and symbol not in seen:
            seen.append(symbol)
    return seen


def create_test_request(
    *,
    actor: Any,
    sample: Sample,
    test_type: TestType,
    method_version: MethodVersion | None = None,
    requested_elements: Iterable[str] | None = None,
    note: str = "",
    confirm_duplicate: bool = False,
) -> TestRequest:
    """Record one test request for a sample, after checking elements and duplicates."""
    if sample.status == Sample.Status.VOIDED:
        raise SampleError(
            "sample_voided", "برای نمونهٔ باطل درخواست آزمون ثبت نمی‌شود."
        )
    requested = normalize_elements(requested_elements)
    allowed, method_symbols = _allowed_elements(method_version=method_version)
    if method_symbols:
        unknown = [symbol for symbol in requested if symbol not in method_symbols]
        if unknown:
            raise SampleError(
                "element_not_in_method",
                "این عناصر در فهرست عناصر روش نیستند: " + "، ".join(unknown),
            )
    else:
        unknown = [symbol for symbol in requested if symbol not in allowed]
        if unknown:
            raise SampleError(
                "unknown_element",
                "این عناصر در فهرست عناصر فعال نیستند: " + "، ".join(unknown),
            )

    if not requested:
        # FR-001 keeps the request, but the empty list is never silent (Phase 0).
        warning = True
    else:
        warning = False

    duplicate = _is_duplicate(
        sample=sample,
        test_type=test_type,
        method_version=method_version,
        requested=requested,
    )
    if duplicate and not confirm_duplicate:
        raise SampleError(
            "duplicate_request",
            "درخواستی با همین نوع آزمون، روش و عناصر برای این نمونه ثبت شده است؛ "
            "برای ثبت دوباره تأیید صریح لازم است.",
        )

    with transaction.atomic():
        row = TestRequest.objects.create(
            sample=sample,
            test_type=test_type,
            method_version=method_version,
            requested_elements=requested,
            element_warning=warning,
            duplicate_confirmed=bool(duplicate and confirm_duplicate),
            note=(note or "").strip(),
            requested_by=_actor(actor),
        )
    return row


def _is_duplicate(
    *,
    sample: Sample,
    test_type: TestType,
    method_version: MethodVersion | None,
    requested: list[str],
) -> bool:
    candidates = TestRequest.objects.filter(
        sample=sample, test_type=test_type, method_version=method_version
    ).exclude(status=TestRequest.Status.CANCELLED)
    wanted = sorted(requested)
    for row in candidates:
        if sorted(row.requested_elements or []) == wanted:
            return True
    return False


def transition_status(
    *,
    actor: Any,
    sample: Sample,
    to_status: str,
    reason: str = "",
    allow_backward: bool = False,
) -> Sample:
    """Move a sample one step and record who, when and why."""
    reason = (reason or "").strip()
    if to_status not in Sample.Status.values:
        raise SampleError("unknown_status", "وضعیت درخواستی شناخته‌شده نیست.")
    current = sample.status
    if to_status == current:
        raise SampleError("status_unchanged", "وضعیت نمونه تغییر نکرده است.")

    forward = STATUS_FLOW.get(current, ())
    backward = BACKWARD_FLOW.get(current, ())
    if to_status in backward and not forward:
        if not allow_backward:
            raise SampleError(
                "transition_not_allowed",
                "بازگشت از وضعیت «گزارش‌شده» فقط با مجوز ویژه و دلیل ممکن است.",
            )
        if not reason:
            raise SampleError(
                "reason_required", "بازگشت وضعیت بدون دلیل ثبت نمی‌شود."
            )
    elif to_status not in forward:
        raise SampleError(
            "transition_not_allowed",
            f"گذار از «{STATUS_LABELS.get(current, current)}» به "
            f"«{STATUS_LABELS.get(to_status, to_status)}» مجاز نیست.",
        )
    if to_status == Sample.Status.VOIDED and not reason:
        raise SampleError("reason_required", "دلیل باطل‌سازی اجباری است.")

    with transaction.atomic():
        sample.status = to_status
        sample.save(update_fields=["status"])
        SampleStatusEvent.objects.create(
            sample=sample,
            from_status=current,
            to_status=to_status,
            reason=reason,
            actor=_actor(actor),
        )
    return sample


def void_sample(*, actor: Any, sample: Sample, reason: str) -> Sample:
    """Refuse a delete, record a void instead (FR-007)."""
    reason = (reason or "").strip()
    if not reason:
        raise SampleError("reason_required", "دلیل باطل‌سازی اجباری است.")
    if sample.status == Sample.Status.VOIDED:
        raise SampleError("already_voided", "این نمونه قبلاً باطل شده است.")
    if sample.status == Sample.Status.REPORTED:
        raise SampleError(
            "reported_not_voidable",
            "نمونهٔ گزارش‌شده باطل نمی‌شود؛ اصلاحیه لازم است.",
        )
    with transaction.atomic():
        previous = sample.status
        sample.status = Sample.Status.VOIDED
        sample.voided_at = timezone.now()
        sample.void_reason = reason
        sample.save(update_fields=["status", "voided_at", "void_reason"])
        SampleStatusEvent.objects.create(
            sample=sample,
            from_status=previous,
            to_status=Sample.Status.VOIDED,
            reason=reason,
            actor=_actor(actor),
        )
    return sample


def ensure_case(*, sample: Sample, actor: Any = None) -> Case:
    """Attach a simple case to a sample that has none (FR-006)."""
    if sample.case_id:
        return sample.case
    case, _created = Case.objects.get_or_create(
        project=sample.project,
        code=f"AUTO-{sample.reception_number}",
        defaults={"title": "پروندهٔ خودکار"},
    )
    if sample.case_id is None:
        from .reception import attach_case

        attach_case(
            sample=sample,
            case=case,
            reason="ساخت خودکار پرونده برای نمونهٔ بدون پرونده",
            actor=actor,
        )
    return case


def search_samples(query: str, *, limit: int = 50) -> list[dict]:
    """Find samples by acceptance number, client reference, project or raw device id."""
    text = (query or "").strip()
    if not text:
        return []

    mapping_rows = list(
        SampleIdMapping.objects.filter(raw_text__icontains=text)
        .select_related("sample")
        .values("raw_text", "sample__code", "status")[:limit]
    )
    codes = {row["sample__code"] for row in mapping_rows}

    queryset = (
        Sample.objects.select_related("project", "case")
        .filter(
            Q(reception_number__icontains=text)
            | Q(client_reference__icontains=text)
            | Q(project__code__icontains=text)
            | Q(project__name__icontains=text)
            | Q(case__code__icontains=text)
            | Q(case__title__icontains=text)
            | Q(reception_number__in=codes)
            | Q(client_reference__in=codes)
        )
        .order_by("-accepted_at", "-id")[:limit]
    )

    results: list[dict] = []
    for sample in queryset:
        keys = {sample.reception_number, sample.client_reference}
        hits = [row for row in mapping_rows if row["sample__code"] in keys]
        matched_raw = sorted({row["raw_text"] for row in hits})
        unapproved = any(
            row["status"] == SampleIdMapping.Status.DRAFT for row in hits
        )
        results.append(
            {
                "sample": sample,
                "matched_raw_ids": matched_raw,
                # FR-004: an unconfirmed mapping is labelled, never silently trusted.
                "mapping_status": "draft" if unapproved else "approved",
            }
        )
    return results


def status_counts(samples: Iterable[Sample]) -> dict[str, int]:
    counts = {value: 0 for value in Sample.Status.values}
    for row in samples:
        counts[row.status] = counts.get(row.status, 0) + 1
    return counts


__all__ = [
    "BACKWARD_FLOW",
    "STATUS_FLOW",
    "STATUS_LABELS",
    "create_test_request",
    "ensure_case",
    "normalize_elements",
    "search_samples",
    "status_counts",
    "transition_status",
    "void_sample",
]
