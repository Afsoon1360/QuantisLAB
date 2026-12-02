"""Role assignment and second-eye services (009 FR-004 … FR-008).

Rules implemented here, with no heuristics:
* only an active ``admin`` may grant or revoke a role;
* nobody may change their own roles (that also prevents an admin from removing the
  administrator role from themselves — FR-007);
* the last active ``admin`` can never be revoked;
* approval requires someone other than the creator of the version (second eye), and
  only an ``admin`` may override that rule with a non-empty reason;
* every rejection and every override is appended to ``SecurityEvent``.
"""
from __future__ import annotations

from typing import Any

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

from .models import RoleAssignmentEvent, SecurityEvent
from .roles import (
    ROLE_ADMIN,
    ROLE_NAMES,
    ensure_roles_exist,
    has_role,
    roles_for_user,
)


class AccountsError(Exception):
    """A refused accounts operation with a stable machine code."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def record_security_event(
    *,
    actor: Any,
    action: str,
    resource: str = "",
    detail: dict | None = None,
) -> SecurityEvent:
    """Append one security row; never raises for an anonymous caller."""
    authenticated = getattr(actor, "is_authenticated", False)
    return SecurityEvent.objects.create(
        actor=actor if authenticated else None,
        actor_username=(getattr(actor, "username", "") or "") if authenticated else "",
        action=action,
        resource=str(resource)[:200],
        detail=dict(detail or {}),
    )


def active_admin_count() -> int:
    """Number of active accounts holding the administrator role."""
    return (
        get_user_model()
        .objects.filter(is_active=True, groups__name=ROLE_ADMIN)
        .distinct()
        .count()
    )


def _owner_id(version_or_user_id: Any) -> int | None:
    """Accept a version object with ``created_by_id`` or a plain user id."""
    if version_or_user_id is None:
        return None
    if isinstance(version_or_user_id, int):
        return version_or_user_id
    return getattr(version_or_user_id, "created_by_id", None)


def assert_second_eye(version: Any, actor: Any, *, resource: str = "") -> None:
    """Refuse an approval when the actor created the same version (FR-004).

    ``version`` may be a model instance exposing ``created_by_id`` or the id itself;
    a version without a recorded creator is allowed through, because there is no
    self-approval to prevent.
    """
    owner_id = _owner_id(version)
    actor_id = getattr(actor, "pk", None)
    if owner_id is None or actor_id is None:
        return
    if owner_id != actor_id:
        return

    record_security_event(
        actor=actor,
        action=SecurityEvent.Action.SECOND_EYE_REJECTED,
        resource=resource,
        detail={"created_by_id": owner_id},
    )
    raise AccountsError(
        "second_eye_rejected",
        "تأیید نسخه توسط سازندهٔ همان نسخه مجاز نیست؛ شخص دیگری باید تأیید کند.",
    )


def override_second_eye(
    version: Any, actor: Any, reason: str, *, resource: str = ""
) -> SecurityEvent:
    """Break the second-eye rule as an admin, with a mandatory reason (FR-005)."""
    cleaned = (reason or "").strip()
    if not has_role(actor, ROLE_ADMIN):
        record_security_event(
            actor=actor,
            action=SecurityEvent.Action.PERMISSION_DENIED,
            resource=resource,
            detail={"operation": "second_eye_override", "roles": roles_for_user(actor)},
        )
        raise AccountsError(
            "not_admin", "نقض اصل چشم دوم فقط با نقش مدیر سامانه ممکن است."
        )
    if not cleaned:
        record_security_event(
            actor=actor,
            action=SecurityEvent.Action.PERMISSION_DENIED,
            resource=resource,
            detail={"operation": "second_eye_override", "missing": "reason"},
        )
        raise AccountsError(
            "reason_required", "نقض اصل چشم دوم بدون دلیل ثبت‌شده مجاز نیست."
        )

    return record_security_event(
        actor=actor,
        action=SecurityEvent.Action.SECOND_EYE_OVERRIDE,
        resource=resource,
        detail={"created_by_id": _owner_id(version), "reason": cleaned[:500]},
    )


def _set_role(
    *,
    user: Any,
    role: str,
    grant: bool,
    actor: Any,
    reason: str,
) -> RoleAssignmentEvent | None:
    """Shared body of grant/revoke; returns the event, or None when nothing changed."""
    reason = (reason or "").strip()

    if role not in ROLE_NAMES:
        raise AccountsError("unknown_role", "نقش درخواستی در فهرست نقش‌های ثابت نیست.")

    if not has_role(actor, ROLE_ADMIN):
        record_security_event(
            actor=actor,
            action=SecurityEvent.Action.PERMISSION_DENIED,
            resource="accounts:roles",
            detail={
                "operation": "grant" if grant else "revoke",
                "role": role,
                "roles": roles_for_user(actor),
            },
        )
        raise AccountsError(
            "not_admin", "فقط مدیر سامانه می‌تواند نقش اعطا یا سلب کند."
        )

    if not grant and role == ROLE_ADMIN and user.is_active and active_admin_count() <= 1:
        record_security_event(
            actor=actor,
            action=SecurityEvent.Action.LAST_ADMIN_GUARD,
            resource="accounts:roles",
            detail={"role": role, "target_user_id": getattr(user, "pk", None)},
        )
        raise AccountsError(
            "last_admin_guard",
            "سلب نقش مدیر از آخرین مدیر فعال مجاز نیست؛ ابتدا مدیر دیگری تعیین کنید.",
        )

    if getattr(actor, "pk", None) == getattr(user, "pk", None):
        record_security_event(
            actor=actor,
            action=SecurityEvent.Action.SELF_ROLE_CHANGE_REJECTED,
            resource="accounts:roles",
            detail={"operation": "grant" if grant else "revoke", "role": role},
        )
        raise AccountsError(
            "self_role_change",
            "تغییر نقش خودتان مجاز نیست؛ کاربر دیگری باید این تغییر را انجام دهد.",
        )

    ensure_roles_exist()
    group = Group.objects.get(name=role)
    held = user.groups.filter(pk=group.pk).exists()

    if grant and held:
        return None
    if not grant and not held:
        return None

    if grant:
        user.groups.add(group)
        action = RoleAssignmentEvent.Action.GRANTED
    else:
        user.groups.remove(group)
        action = RoleAssignmentEvent.Action.REVOKED

    return RoleAssignmentEvent.objects.create(
        target_user=user,
        target_username=getattr(user, "username", "") or "",
        role=role,
        action=action,
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        actor_username=(getattr(actor, "username", "") or "")
        if getattr(actor, "is_authenticated", False)
        else "",
        reason=reason[:500],
    )


def assign_role(
    user: Any, role: str, actor: Any, reason: str = ""
) -> RoleAssignmentEvent | None:
    """Grant ``role`` to ``user`` as ``actor`` (admin only)."""
    return _set_role(user=user, role=role, grant=True, actor=actor, reason=reason)


def revoke_role(
    user: Any, role: str, actor: Any, reason: str = ""
) -> RoleAssignmentEvent | None:
    """Revoke ``role`` from ``user`` as ``actor`` (admin only)."""
    return _set_role(user=user, role=role, grant=False, actor=actor, reason=reason)


def set_role(
    user: Any, role: str, actor: Any, *, grant: bool, reason: str = ""
) -> RoleAssignmentEvent | None:
    """Grant or revoke in one call, for the API layer."""
    return _set_role(user=user, role=role, grant=grant, actor=actor, reason=reason)


__all__ = [
    "AccountsError",
    "active_admin_count",
    "assert_second_eye",
    "assign_role",
    "override_second_eye",
    "record_security_event",
    "revoke_role",
    "set_role",
]
