"""DRF permission classes backed by :mod:`apps.accounts.roles`.

Every check is server-side (FR-003): hiding a button in the UI is never the control.
A rejected authenticated call appends a ``SecurityEvent``; anonymous callers are not
recorded, because there is no identity to record and the write would be unbounded
unauthenticated traffic.
"""
from __future__ import annotations

from rest_framework.permissions import BasePermission

from .models import SecurityEvent
from .roles import (
    CAPABILITY_ACCOUNTS_MANAGE,
    CAPABILITY_IMPORT_UPLOAD,
    CAPABILITY_IMPORT_VIEW,
    CAPABILITY_RESULTS_APPROVE,
    CAPABILITY_RULES_APPROVE,
    CAPABILITY_SAMPLES_DEVICE_LIST,
    CAPABILITY_SAMPLES_RECEIVE,
    CAPABILITY_SAMPLES_VIEW,
    ROLE_ADMIN,
    ROLE_OPERATOR,
    ROLE_TECHNICAL_MANAGER,
    capabilities_for_user,
    has_capability,
    has_role,
    roles_for_user,
)
from .services import record_security_event

SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


class _CapabilityPermission(BasePermission):
    message = "این عملیات به نقش مناسب نیاز دارد."
    capability: str = ""
    required_role: str = ""

    def _granted(self, user: object) -> bool:
        if self.required_role:
            return has_role(user, self.required_role)
        return has_capability(user, self.capability)

    def has_permission(self, request, view) -> bool:
        user = getattr(request, "user", None)
        if not getattr(user, "is_authenticated", False):
            return False
        if self._granted(user):
            return True

        # An inactive account is refused with its own reason, and the attempt is
        # still recorded: FR-008 covers every refused access by a known identity.
        record_security_event(
            actor=user,
            action=SecurityEvent.Action.PERMISSION_DENIED,
            resource=f"{request.method} {request.path}"[:200],
            detail={
                "reason": "inactive_account"
                if not getattr(user, "is_active", False)
                else "missing_role",
                "required_capability": self.capability or None,
                "required_role": self.required_role or None,
                "roles": roles_for_user(user),
            },
        )
        return False


class IsOperator(_CapabilityPermission):
    required_role = ROLE_OPERATOR


class IsTechnicalManager(_CapabilityPermission):
    required_role = ROLE_TECHNICAL_MANAGER


class IsAdmin(_CapabilityPermission):
    required_role = ROLE_ADMIN


class CanApproveVersion(_CapabilityPermission):
    """Approving a QC rule or a result needs the scientific role (or an admin)."""

    capability = CAPABILITY_RESULTS_APPROVE

    def _granted(self, user: object) -> bool:
        capabilities = capabilities_for_user(user)
        return (
            CAPABILITY_RESULTS_APPROVE in capabilities
            or CAPABILITY_RULES_APPROVE in capabilities
        )


class CanManageAccounts(_CapabilityPermission):
    capability = CAPABILITY_ACCOUNTS_MANAGE


class CanUseImports(_CapabilityPermission):
    """Reading raw files needs ``import.view``; changing them needs ``import.upload``."""

    def _granted(self, user: object) -> bool:
        required = (
            CAPABILITY_IMPORT_VIEW
            if self._is_safe_request
            else CAPABILITY_IMPORT_UPLOAD
        )
        return has_capability(user, required)

    _is_safe_request = True

    def has_permission(self, request, view) -> bool:
        self._is_safe_request = request.method in SAFE_METHODS
        if self._is_safe_request:
            self.capability = CAPABILITY_IMPORT_VIEW
        else:
            self.capability = CAPABILITY_IMPORT_UPLOAD
        return super().has_permission(request, view)


class CanUseSamples(_CapabilityPermission):
    """Reading samples needs ``samples.view``; changing them needs ``samples.receive``.

    The reception role works only here; the laboratory and scientific roles keep
    both capabilities, so the existing sample workflow is unchanged (025 FR-002).
    """

    _is_safe_request = True

    def has_permission(self, request, view) -> bool:
        self._is_safe_request = request.method in SAFE_METHODS
        self.capability = (
            CAPABILITY_SAMPLES_VIEW
            if self._is_safe_request
            else CAPABILITY_SAMPLES_RECEIVE
        )
        return super().has_permission(request, view)


class CanUseDeviceList(_CapabilityPermission):
    """Issuing the instrument list and labels needs ``samples.device_list``."""

    capability = CAPABILITY_SAMPLES_DEVICE_LIST


#: Public alias so other apps can build their own role checks on the same matrix.
RoleCapabilityPermission = _CapabilityPermission

__all__ = [
    "RoleCapabilityPermission",
    "CanApproveVersion",
    "CanManageAccounts",
    "CanUseDeviceList",
    "CanUseImports",
    "CanUseSamples",
    "IsAdmin",
    "IsOperator",
    "IsTechnicalManager",
]
