"""Six guards that must all hold before ``approved_auto`` may change a result (A29)."""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from apps.rules.models import CorrectionRuleVersion, MethodVersion

from .qc_kinds import QcKind


@dataclass
class GuardResult:
    allowed: bool
    reasons: list[str] = field(default_factory=list)
    checks: dict[str, bool] = field(default_factory=dict)


QC_ACCEPTED = "accepted"


def can_apply_auto(
    *,
    method: MethodVersion,
    rule: CorrectionRuleVersion | None,
    qc_status: str,
    factor: Decimal | None,
    unit_matches: bool,
    within_range: bool,
    conflicts: bool = False,
    extrapolated: bool = False,
    qc_kind: str = QcKind.RECOVERY,
) -> GuardResult:
    """All six guards must pass; nothing here can relax a guard.

    The guards are: approved method, approved correction rule, accepted QC, a defined
    factor inside the permitted range, matching units, and no conflict/extrapolation.
    """
    checks = {
        "method_approved": method.status == MethodVersion.Status.APPROVED,
        "method_not_hypothetical": not method.is_hypothetical,
        "mode_approved_auto": method.execution_mode == "approved_auto",
        "rule_present": rule is not None,
        "rule_approved": bool(
            rule is not None and rule.status == CorrectionRuleVersion.Status.APPROVED
        ),
        "rule_not_hypothetical": bool(rule is not None and not rule.is_hypothetical),
        "qc_accepted": qc_status == QC_ACCEPTED,
        "factor_defined": factor is not None,
        "units_match": bool(unit_matches),
        "within_range": bool(within_range),
        "no_conflict": not conflicts,
        "no_extrapolation": not extrapolated,
    }
    failed = [name for name, ok in checks.items() if not ok]
    return GuardResult(allowed=not failed, reasons=failed, checks=checks)


__all__ = ["GuardResult", "QC_ACCEPTED", "can_apply_auto"]
