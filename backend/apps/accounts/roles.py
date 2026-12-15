"""Single source of truth for roles and capabilities (009 FR-001, FR-010).

The three roles are fixed Django groups with stable machine names, so features
004/006/007 consume them from here instead of redefining them.

Constitution §10 (default deny): a user with no role has no capability at all.
Roles are never inferred from ``is_staff``/``is_superuser`` — those flags only
gate the Django admin, and every API permission is decided by a role below.
"""
from __future__ import annotations

from django.contrib.auth.models import Group

ROLE_RECEPTION = "reception"
ROLE_OPERATOR = "operator"
ROLE_TECHNICAL_MANAGER = "technical_manager"
ROLE_ADMIN = "admin"

ROLE_NAMES: tuple[str, ...] = (
    ROLE_RECEPTION,
    ROLE_OPERATOR,
    ROLE_TECHNICAL_MANAGER,
    ROLE_ADMIN,
)

ROLE_LABELS = {
    ROLE_RECEPTION: "پذیرش",
    ROLE_OPERATOR: "کارشناس آزمایشگاه",
    ROLE_TECHNICAL_MANAGER: "مسئول فنی",
    ROLE_ADMIN: "مدیر سامانه",
}

ROLE_CHOICES = [(name, ROLE_LABELS[name]) for name in ROLE_NAMES]

CAPABILITY_IMPORT_VIEW = "import.view"
CAPABILITY_IMPORT_UPLOAD = "import.upload"
CAPABILITY_RULES_APPROVE = "rules.approve"
CAPABILITY_RESULTS_APPROVE = "results.approve"
CAPABILITY_ACCOUNTS_MANAGE = "accounts.manage"
CAPABILITY_SAMPLES_VIEW = "samples.view"
CAPABILITY_SAMPLES_RECEIVE = "samples.receive"
CAPABILITY_SAMPLES_DEVICE_LIST = "samples.device_list"

ALL_CAPABILITIES = (
    CAPABILITY_IMPORT_VIEW,
    CAPABILITY_IMPORT_UPLOAD,
    CAPABILITY_RULES_APPROVE,
    CAPABILITY_RESULTS_APPROVE,
    CAPABILITY_ACCOUNTS_MANAGE,
    CAPABILITY_SAMPLES_VIEW,
    CAPABILITY_SAMPLES_RECEIVE,
    CAPABILITY_SAMPLES_DEVICE_LIST,
)

_SAMPLE_CAPABILITIES = frozenset(
    {
        CAPABILITY_SAMPLES_VIEW,
        CAPABILITY_SAMPLES_RECEIVE,
        CAPABILITY_SAMPLES_DEVICE_LIST,
    }
)

# Capability matrix (spec §11: four access groups). ``reception`` only works with
# samples and the device list; ``operator`` additionally loads raw files;
# ``technical_manager`` approves rules/results; ``admin`` manages accounts.
ROLE_CAPABILITIES: dict[str, frozenset[str]] = {
    ROLE_RECEPTION: _SAMPLE_CAPABILITIES,
    ROLE_OPERATOR: frozenset(
        {CAPABILITY_IMPORT_VIEW, CAPABILITY_IMPORT_UPLOAD} | _SAMPLE_CAPABILITIES
    ),
    ROLE_TECHNICAL_MANAGER: frozenset(
        {
            CAPABILITY_IMPORT_VIEW,
            CAPABILITY_IMPORT_UPLOAD,
            CAPABILITY_RULES_APPROVE,
            CAPABILITY_RESULTS_APPROVE,
        }
        | _SAMPLE_CAPABILITIES
    ),
    ROLE_ADMIN: frozenset(ALL_CAPABILITIES),
}


def ensure_roles_exist() -> dict[str, Group]:
    """Create the three fixed groups if they are missing; never deletes one."""
    groups: dict[str, Group] = {}
    for name in ROLE_NAMES:
        group, _created = Group.objects.get_or_create(name=name)
        groups[name] = group
    return groups


def roles_for_user(user: object) -> list[str]:
    """The known roles the user holds, in a stable order.

    Unknown groups are ignored: an unrelated group name never grants access.
    """
    if not getattr(user, "is_authenticated", False) or not getattr(user, "pk", None):
        return []
    held = set(user.groups.values_list("name", flat=True))
    return [name for name in ROLE_NAMES if name in held]


def has_role(user: object, role: str) -> bool:
    """True only for an active account that currently holds ``role``."""
    if not getattr(user, "is_active", False):
        return False
    return role in roles_for_user(user)


def is_admin(user: object) -> bool:
    return has_role(user, ROLE_ADMIN)


def capabilities_for_user(user: object) -> set[str]:
    capabilities: set[str] = set()
    for role in roles_for_user(user):
        capabilities |= ROLE_CAPABILITIES[role]
    if not getattr(user, "is_active", False):
        return set()
    return capabilities


def has_capability(user: object, capability: str) -> bool:
    return capability in capabilities_for_user(user)


__all__ = [
    "ALL_CAPABILITIES",
    "CAPABILITY_ACCOUNTS_MANAGE",
    "CAPABILITY_IMPORT_UPLOAD",
    "CAPABILITY_IMPORT_VIEW",
    "CAPABILITY_RESULTS_APPROVE",
    "CAPABILITY_RULES_APPROVE",
    "CAPABILITY_SAMPLES_DEVICE_LIST",
    "CAPABILITY_SAMPLES_RECEIVE",
    "CAPABILITY_SAMPLES_VIEW",
    "ROLE_ADMIN",
    "ROLE_RECEPTION",
    "ROLE_CAPABILITIES",
    "ROLE_CHOICES",
    "ROLE_LABELS",
    "ROLE_NAMES",
    "ROLE_OPERATOR",
    "ROLE_TECHNICAL_MANAGER",
    "capabilities_for_user",
    "ensure_roles_exist",
    "has_capability",
    "has_role",
    "is_admin",
    "roles_for_user",
]
