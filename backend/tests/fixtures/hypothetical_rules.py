"""Hypothetical rule versions for tests — explicitly labelled, never lab approved.

Every builder here writes a **synthetic** rule with a clearly marked label. These
numbers are fixtures, not approved laboratory limits, and must never be presented as
the laboratory's method (constitution §4, spec assumption).
"""
from __future__ import annotations

from decimal import Decimal

from apps.rules.models import (
    CorrectionRuleVersion,
    MeasurementLimit,
    MethodVersion,
    MethodWavelength,
    NumberPolicy,
    QcRuleVersion,
    QualifierPolicy,
    ReferenceMaterial,
    ReferenceValue,
)

LABEL = "HYPOTHETICAL APPROVED RULE - NOT LAB APPROVED"


def build_method(
    *,
    actor=None,
    method_code: str = "HYP-METHOD",
    version_number: int = 1,
    status: str = MethodVersion.Status.DRAFT,
    execution_mode: str = "off",
    is_hypothetical: bool = True,
    approved_by=None,
    method_name: str = "روش فرضی آزمون",
    **fields,
) -> MethodVersion:
    """Create a synthetic method version, approved only when the caller asks."""
    method = MethodVersion.objects.create(
        method_code=method_code,
        method_name=f"{method_name} ({LABEL})",
        version_number=version_number,
        status=status,
        execution_mode=execution_mode,
        is_hypothetical=is_hypothetical,
        note=LABEL,
        created_by=actor,
        approved_by=approved_by if status == MethodVersion.Status.APPROVED else None,
        **fields,
    )
    return method


def add_wavelength(
    method: MethodVersion, *, element: str = "Cu", wavelength_nm: str = "324.754", unit: str = "nm"
) -> MethodWavelength:
    return MethodWavelength.objects.create(
        method_version=method,
        element=element,
        base_wavelength_nm=Decimal(wavelength_nm),
        unit=unit,
        reason=LABEL,
    )


def build_limit(
    method: MethodVersion,
    *,
    element: str = "Cu",
    limit_kind: str = "low_report",
    value: str = "0.01",
    unit: str = "mg/L",
    meaning_confirmed: bool = False,
    note: str = LABEL,
) -> MeasurementLimit:
    """A synthetic limit row for a *draft* method; labelled, never lab approved."""
    return MeasurementLimit.objects.create(
        method_version=method,
        element=element,
        limit_kind=limit_kind,
        value=Decimal(str(value)),
        unit=unit,
        meaning_confirmed=meaning_confirmed,
        note=note,
    )


def build_number_policy(
    method: MethodVersion,
    *,
    element: str = "Cu",
    significant_digits: int = 3,
    rounding_mode: str = "half_up",
    uncertainty_text: str = "",
) -> NumberPolicy:
    return NumberPolicy.objects.create(
        method_version=method,
        element=element,
        significant_digits=significant_digits,
        rounding_mode=rounding_mode,
        uncertainty_text=uncertainty_text,
        note=LABEL,
    )


def build_qualifier_policy(
    method: MethodVersion,
    *,
    under_limit_style: str = "undefined",
    over_limit_style: str = "undefined",
    negative_behavior: str = "undefined",
    zero_behavior: str = "undefined",
) -> QualifierPolicy:
    return QualifierPolicy.objects.create(
        method_version=method,
        under_limit_style=under_limit_style,
        over_limit_style=over_limit_style,
        negative_behavior=negative_behavior,
        zero_behavior=zero_behavior,
        note=LABEL,
    )


def build_qc_rule(
    *,
    actor=None,
    rule_set_code: str = "HYP-QC",
    version_number: int = 1,
    status: str = QcRuleVersion.Status.DRAFT,
    qc_type: str = "crm_recovery",
    element: str = "Cu",
    level_code: str = "high",
    comparison_basis: str = "percent_of_certified",
    unit: str = "%",
    lower_limit: str | Decimal | None = "90",
    upper_limit: str | Decimal | None = "110",
    concentration_floor: str | Decimal | None = None,
    concentration_floor_limit: str | Decimal | None = None,
    method=None,
    is_hypothetical: bool = True,
    approved_by=None,
    **fields,
) -> QcRuleVersion:
    def dec(value):
        return None if value is None else Decimal(str(value))

    return QcRuleVersion.objects.create(
        rule_set_code=rule_set_code,
        version_number=version_number,
        status=status,
        qc_type=qc_type,
        element=element,
        level_code=level_code,
        comparison_basis=comparison_basis,
        unit=unit,
        lower_limit=dec(lower_limit),
        upper_limit=dec(upper_limit),
        concentration_floor=dec(concentration_floor),
        concentration_floor_limit=dec(concentration_floor_limit),
        method_version=method,
        is_hypothetical=is_hypothetical,
        note=LABEL,
        created_by=actor,
        approved_by=approved_by if status == QcRuleVersion.Status.APPROVED else None,
        **fields,
    )


def build_correction_rule(
    *,
    actor=None,
    rule_set_code: str = "HYP-CORR",
    version_number: int = 1,
    status: str = CorrectionRuleVersion.Status.DRAFT,
    correction_type: str = "dilution_factor",
    unit: str = "mg/L",
    min_observed: str | Decimal | None = None,
    max_factor: str | Decimal | None = None,
    method=None,
    is_hypothetical: bool = True,
    approved_by=None,
    **fields,
) -> CorrectionRuleVersion:
    def dec(value):
        return None if value is None else Decimal(str(value))

    return CorrectionRuleVersion.objects.create(
        rule_set_code=rule_set_code,
        version_number=version_number,
        status=status,
        correction_type=correction_type,
        unit=unit,
        min_observed=dec(min_observed),
        max_factor=dec(max_factor),
        method_version=method,
        is_hypothetical=is_hypothetical,
        note=LABEL,
        created_by=actor,
        approved_by=approved_by if status == CorrectionRuleVersion.Status.APPROVED else None,
        **fields,
    )


def build_reference_material(
    *, actor=None, code: str = "HYP-CRM", name: str = "مادهٔ مرجع فرضی", **fields
) -> ReferenceMaterial:
    return ReferenceMaterial.objects.create(
        code=code, name=f"{name} ({LABEL})", created_by=actor, note=LABEL, **fields
    )


def add_reference_value(
    material: ReferenceMaterial,
    *,
    element: str = "Cu",
    certified_value: str = "1.00",
    unit: str = "mg/L",
    uncertainty: str | None = None,
) -> ReferenceValue:
    return ReferenceValue.objects.create(
        material=material,
        element=element,
        certified_value=Decimal(certified_value),
        unit=unit,
        uncertainty=None if uncertainty is None else Decimal(uncertainty),
    )
