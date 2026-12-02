"""Rule permission classes (004 T003, T019).

Roles are never redefined here: everything comes from ``apps.accounts``.
"""
from __future__ import annotations

from apps.accounts.permissions import CanApproveVersion, RoleCapabilityPermission
from apps.accounts.roles import CAPABILITY_IMPORT_VIEW


class CanReadRules(RoleCapabilityPermission):
    """Any role may read the approved catalogue; anonymous users may not."""

    capability = CAPABILITY_IMPORT_VIEW


class IsTechnicalManager(CanApproveVersion):
    """Approval-level access, reusing the accounts capability (T019)."""


#: Readable alias: every rule mutation uses this class.
CanManageRules = IsTechnicalManager

__all__ = ["CanManageRules", "CanReadRules", "IsTechnicalManager"]
