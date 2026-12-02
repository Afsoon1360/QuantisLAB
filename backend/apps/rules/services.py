"""Version lifecycle services for method/QC/correction rules (004).

Every refusal is a :class:`RulesError` with a stable code. Nothing here invents a
threshold, a unit or a wavelength: those come from the stored version only.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from apps.accounts.models import SecurityEvent
from apps.accounts.roles import CAPABILITY_RULES_APPROVE, has_capability
from apps.accounts.services import (
    AccountsError,
    assert_second_eye,
    override_second_eye,
    record_security_event,
)

from .models import (
    CorrectionRuleVersion,
    MethodVersion,
    MethodWavelength,
    QcRuleVersion,
    ReferenceMaterial,
    ReferenceValue,
    RuleApprovalEvent,
    VersionPin,
)

MANAGER_CAPABILITY = CAPABILITY_RULES_APPROVE


class RulesError(Exception):
    """A refused rule operation with a stable machine code."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


# --------------------------------------------------------------------------- helpers


def _require_manager(actor: Any, *, operation: str) -> None:
    if has_capability(actor, MANAGER_CAPABILITY):
        return
    record_security_event(
        actor=actor,
        action=SecurityEvent.Action.PERMISSION_DENIED,
        resource=f"rules:{operation}",
        detail={"required_capability": MANAGER_CAPABILITY, "operation": operation},
    )
    raise RulesError(
        "not_technical_manager",
        "این عملیات فقط برای نقش مسئول فنی (یا مدیر سامانه) مجاز است.",
    )


def _version_event(version, action: str, actor: Any, note: str = "", **detail) -> RuleApprovalEvent:
    payload = {}
    if isinstance(version, MethodVersion):
        payload["method_version"] = version
    elif isinstance(version, QcRuleVersion):
        payload["qc_rule_version"] = version
    elif isinstance(version, CorrectionRuleVersion):
        payload["correction_rule_version"] = version
    else:  # pragma: no cover - defensive
        raise TypeError("unknown version type")

    return RuleApprovalEvent.objects.create(
        **payload,
        action=action,
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        actor_username=(getattr(actor, "username", "") or "")
        if getattr(actor, "is_authenticated", False)
        else "",
        note=(note or "")[:500],
        detail=dict(detail),
    )


def _next_version_number(model, code_field: str, code: str) -> int:
    highest = (
        model.objects.filter(**{code_field: code}).aggregate(top=Max("version_number"))["top"]
        or 0
    )
    return highest + 1


def _locked_version(model, pk: int):
    """Lock one version row for an atomic transition."""
    return model.objects.select_for_update().filter(pk=pk).first()


# --------------------------------------------------------------------- lifecycle


def approve_version(
    version,
    actor: Any,
    note: str = "",
    *,
    override_reason: str = "",
) -> Any:
    """Approve a draft: technical role + second eye + conflict check (FR-002/003/013)."""
    _require_manager(actor, operation="approve")

    # Read the current row first: the caller may hold a stale in-memory instance.
    snapshot = type(version).objects.filter(pk=version.pk).first()
    if snapshot is None:
        raise RulesError("not_found", "نسخه یافت نشد.")
    if snapshot.status != snapshot.Status.DRAFT:
        raise RulesError(
            "invalid_transition",
            "فقط نسخهٔ پیش‌نویس قابل تأیید است؛ برای تغییر، نسخهٔ جدید بسازید.",
        )

    # The second-eye decision is recorded outside the write transaction below, so a
    # refused approval leaves its SecurityEvent/override event in place.
    version = snapshot
    if (version.created_by_id or None) == getattr(actor, "pk", None):
        try:
            assert_second_eye(version, actor, resource=f"rules:approve:{version.pk}")
        except AccountsError as exc:
            if not override_reason.strip():
                raise RulesError(exc.code, exc.message) from exc
            try:
                override_second_eye(
                    version,
                    actor,
                    override_reason,
                    resource=f"rules:approve:{version.pk}",
                )
            except AccountsError as override_exc:
                raise RulesError(override_exc.code, override_exc.message) from override_exc
            _version_event(
                version,
                RuleApprovalEvent.Action.SECOND_EYE_OVERRIDE,
                actor,
                override_reason,
                created_by_id=version.created_by_id,
            )

    if isinstance(version, QcRuleVersion):
        conflicts = detect_conflicts(version)
        if conflicts:
            raise RulesError(
                "conflicting_rules",
                "قاعدهٔ مصوب متناقض در همین دامنه وجود دارد؛ پیش از تأیید آن را رفع کنید: "
                + ", ".join(sorted({entry["rule_set_code"] for entry in conflicts})),
            )

    if isinstance(version, MethodVersion) and version.is_hypothetical:
        if version.execution_mode == "approved_auto":
            raise RulesError(
                "hypothetical_not_approved_auto",
                "نسخهٔ فرضی نمی‌تواند حالت اجرای approved_auto بگیرد.",
            )

    with transaction.atomic():
        version = _locked_version(type(version), version.pk)
        if version.status != version.Status.DRAFT:
            raise RulesError(
                "invalid_transition",
                "فقط نسخهٔ پیش‌نویس قابل تأیید است؛ برای تغییر، نسخهٔ جدید بسازید.",
            )
        version.status = version.Status.APPROVED
        version.approved_by = actor if getattr(actor, "is_authenticated", False) else None
        version.approved_at = timezone.now()
        version.save()

        _version_event(version, RuleApprovalEvent.Action.APPROVED, actor, note)
    return version


def reject_version(version, actor: Any, note: str = "") -> RuleApprovalEvent:
    """Record a rejection; the version stays a draft (FR-009)."""
    _require_manager(actor, operation="reject")
    stored_status = (
        type(version).objects.filter(pk=version.pk).values_list("status", flat=True).first()
    )
    if stored_status != version.Status.DRAFT:
        raise RulesError("invalid_transition", "فقط نسخهٔ پیش‌نویس قابل رد است.")
    return _version_event(version, RuleApprovalEvent.Action.REJECTED, actor, note)


def retire_version(version, actor: Any, note: str = "") -> Any:
    """Retire an approved version; it stays readable but cannot be chosen again."""
    _require_manager(actor, operation="retire")
    with transaction.atomic():
        version = _locked_version(type(version), version.pk)
        if version is None:
            raise RulesError("not_found", "نسخه یافت نشد.")
        if version.status != version.Status.APPROVED:
            raise RulesError(
                "invalid_transition", "فقط نسخهٔ مصوب قابل منسوخ‌سازی است."
            )
        version.status = version.Status.RETIRED
        version.retired_at = timezone.now()
        version.save()
        _version_event(version, RuleApprovalEvent.Action.RETIRED, actor, note)
    return version


# ------------------------------------------------------------------ draft creation


def create_method_draft(
    *,
    actor: Any,
    method_code: str,
    note: str = "",
    is_hypothetical: bool = False,
    **fields: Any,
) -> MethodVersion:
    """Create the next draft of a method; the version number only increases."""
    _require_manager(actor, operation="create_method")
    method_code = (method_code or "").strip()
    if not method_code:
        raise RulesError("invalid_method_code", "کد روش نمی‌تواند خالی باشد.")

    with transaction.atomic():
        version = MethodVersion.objects.create(
            method_code=method_code,
            version_number=_next_version_number(MethodVersion, "method_code", method_code),
            status=MethodVersion.Status.DRAFT,
            is_hypothetical=is_hypothetical,
            note=note,
            created_by=actor if getattr(actor, "is_authenticated", False) else None,
            **fields,
        )
        _version_event(version, RuleApprovalEvent.Action.SUBMITTED, actor, note)
    return version


def _draft_fields(payload: dict, *, drop: set[str]) -> dict:
    return {key: value for key, value in payload.items() if key not in drop}


def create_qc_rule_draft(*, actor: Any, payload: dict) -> QcRuleVersion:
    """Create the next draft QC rule of a rule set (limits come from the payload)."""
    _require_manager(actor, operation="create_qc_rule")
    code = (payload.get("rule_set_code") or "").strip()
    if not code:
        raise RulesError("invalid_rule_set_code", "کد مجموعهٔ قواعد اجباری است.")

    fields = _draft_fields(
        payload, drop={"rule_set_code", "method_version_id", "note"}
    )
    if fields.get("lower_limit") is None and fields.get("upper_limit") is None:
        raise RulesError("criterion_missing", "قاعده باید حد پایین یا حد بالا داشته باشد.")
    if not (fields.get("unit") or "").strip():
        raise RulesError("unit_required", "واحد قاعده اجباری است.")

    with transaction.atomic():
        version = QcRuleVersion.objects.create(
            rule_set_code=code,
            method_version_id=payload.get("method_version_id"),
            note=(payload.get("note") or "")[:500],
            version_number=_next_version_number(QcRuleVersion, "rule_set_code", code),
            status=QcRuleVersion.Status.DRAFT,
            created_by=actor if getattr(actor, "is_authenticated", False) else None,
            **fields,
        )
        _version_event(version, RuleApprovalEvent.Action.SUBMITTED, actor, payload.get("note", ""))
    return version


def create_correction_rule_draft(*, actor: Any, payload: dict) -> CorrectionRuleVersion:
    """Create the next draft correction rule of a rule set."""
    _require_manager(actor, operation="create_correction_rule")
    code = (payload.get("rule_set_code") or "").strip()
    if not code:
        raise RulesError("invalid_rule_set_code", "کد مجموعهٔ قواعد اجباری است.")
    if not (payload.get("unit") or "").strip():
        raise RulesError("unit_required", "واحد قاعده اجباری است.")

    fields = _draft_fields(
        payload, drop={"rule_set_code", "method_version_id", "note"}
    )
    with transaction.atomic():
        version = CorrectionRuleVersion.objects.create(
            rule_set_code=code,
            method_version_id=payload.get("method_version_id"),
            note=(payload.get("note") or "")[:500],
            version_number=_next_version_number(
                CorrectionRuleVersion, "rule_set_code", code
            ),
            status=CorrectionRuleVersion.Status.DRAFT,
            created_by=actor if getattr(actor, "is_authenticated", False) else None,
            **fields,
        )
        _version_event(
            version, RuleApprovalEvent.Action.SUBMITTED, actor, payload.get("note", "")
        )
    return version


def update_draft(version, *, actor: Any, payload: dict) -> Any:
    """Edit a draft only; an approved version is never rewritten (FR-002)."""
    _require_manager(actor, operation="edit_draft")
    if version.status != version.Status.DRAFT:
        raise RulesError(
            "version_locked",
            "نسخهٔ مصوب/منسوخ قابل ویرایش نیست؛ از مسیر new-draft یک نسخهٔ جدید بسازید.",
        )

    editable = {
        field.name
        for field in type(version)._meta.concrete_fields
        if field.name
        in {
            "method_name",
            "execution_mode",
            "valid_from",
            "valid_to",
            "element",
            "level_code",
            "comparison_basis",
            "unit",
            "lower_limit",
            "upper_limit",
            "concentration_floor",
            "concentration_floor_limit",
            "qc_type",
            "correction_type",
            "min_observed",
            "max_factor",
            "requires_unit_match",
            "note",
        }
    }
    rejected = sorted(set(payload) - editable)
    if rejected:
        raise RulesError(
            "field_not_editable",
            "این فیلدها در نسخهٔ موجود قابل تغییر نیستند: " + ", ".join(rejected),
        )

    for key, value in payload.items():
        setattr(version, key, value)
    version.save()
    return version


def get_or_build_version(model, version, actor: Any) -> Any:
    """Return the version when it is a draft, otherwise a fresh draft copy."""
    if version.status == version.Status.DRAFT:
        return version
    return create_draft_from(version, actor=actor)


def create_draft_from(version, *, actor: Any, note: str = "") -> Any:
    """Copy an approved/retired version into a new draft, keeping the old one intact."""
    _require_manager(actor, operation="new_draft")

    model = type(version)
    code_field = "method_code" if model is MethodVersion else "rule_set_code"
    code = getattr(version, code_field)

    with transaction.atomic():
        payload = {}
        for field in model._meta.concrete_fields:
            if field.primary_key or field.auto_created:
                continue
            if field.name in {
                "status",
                "version_number",
                "approved_by",
                "approved_at",
                "retired_at",
                "created_by",
                "created_at",
                "updated_at",
                "source_version",
                "note",
            }:
                continue
            payload[field.name] = getattr(version, field.name)

        draft = model.objects.create(
            **payload,
            version_number=_next_version_number(model, code_field, code),
            status=model.Status.DRAFT,
            created_by=actor if getattr(actor, "is_authenticated", False) else None,
            source_version=version,
            note=(note or f"نسخهٔ جدید بر پایهٔ نسخهٔ {version.version_number}"),
        )

        if model is MethodVersion:
            for row in version.wavelengths.all():
                MethodWavelength.objects.create(
                    method_version=draft,
                    element=row.element,
                    base_wavelength_nm=row.base_wavelength_nm,
                    unit=row.unit,
                    reason=row.reason,
                )

        _version_event(
            draft,
            RuleApprovalEvent.Action.SUBMITTED,
            actor,
            note,
            source_version_id=version.pk,
        )
    return draft


# ------------------------------------------------------------------ execution mode


def set_execution_mode(method: MethodVersion, actor: Any, mode: str, note: str = "") -> MethodVersion:
    """Change the run mode of an approved method; hypothetical never auto-runs."""
    _require_manager(actor, operation="execution_mode")
    allowed = {key for key, _label in MethodVersion.EXECUTION_MODES}
    if mode not in allowed:
        raise RulesError("invalid_execution_mode", "حالت اجرا باید off، preview یا approved_auto باشد.")
    if method.status != MethodVersion.Status.APPROVED:
        raise RulesError(
            "method_not_approved",
            "حالت اجرا فقط روی نسخهٔ مصوب روش تغییر می‌کند.",
        )
    if method.is_hypothetical and mode == "approved_auto":
        raise RulesError(
            "hypothetical_not_approved_auto",
            "نسخهٔ فرضی نمی‌تواند حالت اجرای approved_auto بگیرد.",
        )

    previous = method.execution_mode
    method.execution_mode = mode
    method.save()
    _version_event(
        method,
        RuleApprovalEvent.Action.EXECUTION_MODE_CHANGED,
        actor,
        note,
        previous=previous,
        new=mode,
    )
    return method


# --------------------------------------------------------------------- resolution


def resolve_active_method(method_code: str, at: date | None = None) -> MethodVersion | None:
    """The approved method version valid at ``at``; never a draft (SC-003)."""
    today = at or timezone.localdate()
    candidates = MethodVersion.objects.filter(
        method_code=method_code, status=MethodVersion.Status.APPROVED
    ).order_by("-version_number")
    for version in candidates:
        if version.valid_from and version.valid_from > today:
            continue
        if version.valid_to and version.valid_to < today:
            continue
        return version
    return None


#: Name used by the engine layer for the same lookup.
resolve_active_version = resolve_active_method


def require_active_method(method_code: str, at: date | None = None) -> MethodVersion:
    method = resolve_active_method(method_code, at)
    if method is None:
        raise RulesError(
            "no_approved_method",
            "هیچ نسخهٔ مصوبی از این روش وجود ندارد؛ ارزیابی QC انجام نمی‌شود.",
        )
    return method


def base_wavelength(method: MethodVersion, element: str) -> Decimal:
    """The method's base wavelength for an element; no wavelength is guessed (A09)."""
    row = method.wavelengths.filter(element=element).first()
    if row is None:
        raise RulesError(
            "wavelength_not_defined",
            f"طول‌موج مبنا برای عنصر {element} در این نسخهٔ روش تعریف نشده است.",
        )
    return row.base_wavelength_nm


def set_base_wavelength(
    method: MethodVersion,
    *,
    element: str,
    wavelength_nm: Decimal,
    unit: str,
    actor: Any,
    reason: str = "",
) -> MethodWavelength:
    """Set the base wavelength on a draft; an approved method needs a new draft."""
    _require_manager(actor, operation="wavelength")
    if method.status != MethodVersion.Status.DRAFT:
        raise RulesError(
            "version_locked",
            "طول‌موج مبنا فقط در نسخهٔ پیش‌نویس تغییر می‌کند؛ از نسخهٔ مصوب یک پیش‌نویس جدید بسازید.",
        )
    if wavelength_nm is None or Decimal(wavelength_nm) <= 0:
        raise RulesError("invalid_wavelength", "طول‌موج باید عددی مثبت باشد.")
    if not (unit or "").strip():
        raise RulesError("unit_required", "واحد طول‌موج اجباری است.")

    row, created = MethodWavelength.objects.update_or_create(
        method_version=method,
        element=element,
        defaults={
            "base_wavelength_nm": wavelength_nm,
            "unit": unit.strip(),
            "reason": (reason or "")[:500],
        },
    )
    return row


# ---------------------------------------------------------------------- conflicts


def rule_domain(rule: QcRuleVersion) -> tuple:
    """The identity of a QC rule's domain; two approved rules here must not disagree.

    A later version of the *same* rule set is a superseding revision, not a conflict
    (A26); two different rule sets claiming one domain are a conflict (A32).
    """
    return (
        rule.method_version_id,
        rule.qc_type,
        rule.element,
        rule.level_code,
        rule.unit,
    )


def _limits(rule: QcRuleVersion) -> tuple:
    return (rule.lower_limit, rule.upper_limit, rule.concentration_floor, rule.concentration_floor_limit)


def detect_conflicts(version: QcRuleVersion) -> list[dict]:
    """Approved QC rules in the same domain with different limits (FR-008, A32)."""
    domain = rule_domain(version)
    others = (
        QcRuleVersion.objects.filter(
            status=QcRuleVersion.Status.APPROVED,
            method_version_id=domain[0],
            qc_type=domain[1],
            element=domain[2],
            level_code=domain[3],
            unit=domain[4],
        )
        .exclude(pk=version.pk)
        .exclude(rule_set_code=version.rule_set_code)
    )

    conflicts = []
    for other in others:
        if _limits(other) != _limits(version):
            conflicts.append(
                {
                    "rule_set_code": other.rule_set_code,
                    "version_number": other.version_number,
                    "id": other.pk,
                }
            )
    return conflicts


def assert_no_conflicts(version: QcRuleVersion) -> None:
    conflicts = detect_conflicts(version)
    if conflicts:
        raise RulesError(
            "conflicting_rules",
            "دو قاعدهٔ مصوب متناقض در یک دامنه وجود دارد؛ پردازش متوقف می‌شود.",
        )


# ----------------------------------------------------------------------- criteria


def criterion_limit(rule: QcRuleVersion, concentration: Decimal | None) -> Decimal:
    """The limit that applies at this concentration (A24); no global fallback."""
    if (
        concentration is not None
        and rule.concentration_floor is not None
        and concentration < rule.concentration_floor
    ):
        if rule.concentration_floor_limit is None:
            raise RulesError(
                "criterion_missing",
                "برای غلظت نزدیک LOQ معیار در نسخهٔ روش ثبت نشده است؛ QC نامشخص است.",
            )
        return rule.concentration_floor_limit
    if rule.upper_limit is not None:
        return rule.upper_limit
    if rule.lower_limit is not None:
        return rule.lower_limit
    raise RulesError(
        "criterion_missing", "این قاعده هیچ حدی ندارد؛ QC نامشخص است."
    )


def assert_within_rule(rule: QcRuleVersion, observed: Decimal, concentration: Decimal | None = None) -> dict:
    """Evaluate one observed value against the stored rule; never fixes it."""
    limit = criterion_limit(rule, concentration)
    passed = observed <= limit
    return {
        "passed": passed,
        "observed": str(observed),
        "limit": str(limit),
        "verdict": "pass" if passed else "review",
        "note": "" if passed else "مقدار از حد نسخهٔ روش بیرون است؛ بازبینی لازم است.",
    }


def publication_allowed(verdicts: list[dict]) -> dict:
    """A failed QC blocks publication; nothing is multiplied to make it pass (A06)."""
    blocking = [
        verdict
        for verdict in verdicts
        if verdict.get("verdict") in {"fail", "review", "reference_missing", "unknown"}
    ]
    return {
        "allowed": not blocking,
        "blocking_count": len(blocking),
        "reasons": [verdict.get("note") or verdict.get("verdict") for verdict in blocking],
        "auto_correction_applied": False,
    }


# ---------------------------------------------------------------- reference data


def reference_value_for(
    material: ReferenceMaterial, element: str, at: date | None = None
) -> ReferenceValue | None:
    today = at or timezone.localdate()
    row = material.values.filter(element=element).first()
    if row is None:
        return None
    if row.valid_from and row.valid_from > today:
        return None
    if row.valid_to and row.valid_to < today:
        return None
    if material.valid_from and material.valid_from > today:
        return None
    if material.valid_to and material.valid_to < today:
        return None
    return row


def qc_reference_status(
    material: ReferenceMaterial, element: str, at: date | None = None
) -> dict:
    """A missing reference value is "unknown", never an acceptance (A04)."""
    row = reference_value_for(material, element, at)
    if row is None:
        return {
            "status": "reference_missing",
            "verdict": "reference_missing",
            "unit": "",
            "note": "مقدار گواهی‌شدهٔ این عنصر در مادهٔ مرجع موجود/معتبر نیست؛ QC نامشخص است.",
            "auto_correction_allowed": False,
        }
    return {
        "status": "ok",
        "verdict": "reference_available",
        "certified_value": str(row.certified_value),
        "unit": row.unit,
        "note": "مقدار گواهی‌شده ثبت شده است.",
        "auto_correction_allowed": False,
    }


def create_reference_material(*, actor: Any, code: str, **fields: Any) -> ReferenceMaterial:
    _require_manager(actor, operation="reference_material")
    code = (code or "").strip()
    if not code:
        raise RulesError("invalid_code", "کد مادهٔ مرجع اجباری است.")
    if ReferenceMaterial.objects.filter(code=code).exists():
        raise RulesError("duplicate_code", "این کد مادهٔ مرجع قبلاً ثبت شده است.")
    return ReferenceMaterial.objects.create(
        code=code,
        created_by=actor if getattr(actor, "is_authenticated", False) else None,
        **fields,
    )


def add_reference_value(
    material: ReferenceMaterial, *, actor: Any, element: str, certified_value: Decimal, unit: str, **fields: Any
) -> ReferenceValue:
    _require_manager(actor, operation="reference_value")
    element = (element or "").strip()
    unit = (unit or "").strip()
    if not element or not unit:
        raise RulesError("invalid_reference_value", "عنصر و واحد مقدار مرجع اجباری است.")
    if certified_value is None or Decimal(certified_value) <= 0:
        raise RulesError("invalid_reference_value", "مقدار گواهی‌شده باید عددی مثبت باشد.")
    return ReferenceValue.objects.update_or_create(
        material=material,
        element=element,
        defaults={"certified_value": certified_value, "unit": unit, **fields},
    )[0]


# --------------------------------------------------------------------------- pins


def pin_versions(
    *,
    method: MethodVersion,
    qc_rule: QcRuleVersion,
    correction_rule: CorrectionRuleVersion | None = None,
    actor: Any,
    subject_label: str = "",
    note: str = "",
) -> VersionPin:
    """Pin a run to exact version ids; a draft can never be pinned (SC-005)."""
    for version in (method, qc_rule, correction_rule):
        if version is None:
            continue
        # Read the stored status: a caller may hold a stale in-memory instance.
        stored_status = (
            type(version)
            .objects.filter(pk=version.pk)
            .values_list("status", flat=True)
            .first()
        )
        if stored_status != version.Status.APPROVED:
            raise RulesError(
                "version_not_approved",
                "فقط نسخهٔ مصوب را می‌توان به اجرا سنجاق کرد؛ نسخهٔ پیش‌نویس ممنوع است.",
            )
    return VersionPin.objects.create(
        method_version=method,
        qc_rule_version=qc_rule,
        correction_rule_version=correction_rule,
        subject_label=(subject_label or "")[:120],
        note=(note or "")[:500],
        created_by=actor if getattr(actor, "is_authenticated", False) else None,
    )


__all__ = [
    "RulesError",
    "add_reference_value",
    "approve_version",
    "create_correction_rule_draft",
    "create_qc_rule_draft",
    "update_draft",
    "assert_no_conflicts",
    "assert_within_rule",
    "base_wavelength",
    "create_draft_from",
    "create_method_draft",
    "create_reference_material",
    "criterion_limit",
    "detect_conflicts",
    "get_or_build_version",
    "pin_versions",
    "publication_allowed",
    "qc_reference_status",
    "reject_version",
    "reference_value_for",
    "require_active_method",
    "resolve_active_method",
    "resolve_active_version",
    "retire_version",
    "set_base_wavelength",
    "set_execution_mode",
]
