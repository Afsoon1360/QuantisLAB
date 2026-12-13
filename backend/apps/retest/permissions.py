"""Retest permissions (016). Roles come from ``apps.accounts`` only.

Reading and recording use the import capabilities the roles already hold; the
decision to select a reading and close a cycle uses the results capability, so the
scientific role keeps that step.
"""
from __future__ import annotations

from apps.accounts.permissions import CanApproveVersion, CanUseImports


class CanReadRetest(CanUseImports):
    """A safe request needs ``import.view``."""


class CanRecordRetest(CanUseImports):
    """A write needs ``import.upload``; the class name documents the intent."""


class CanDecideRetest(CanApproveVersion):
    """Selecting a reading and closing a cycle need the results capability."""


__all__ = ["CanDecideRetest", "CanReadRetest", "CanRecordRetest"]
