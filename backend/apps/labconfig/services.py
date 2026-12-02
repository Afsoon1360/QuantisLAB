"""Services for base configuration and run assignment (010 T013–T020)."""
from __future__ import annotations

from typing import Any

from django.db import transaction

from apps.imports.models import UploadedFile
from apps.rules.models import MethodVersion

from .models import (
    Element,
    Instrument,
    InstrumentRun,
    LabConfigError,
    MethodElement,
    SettingsChangeEvent,
    TestType,
    Unit,
)


def _actor(value: Any):
    return value if getattr(value, "is_authenticated", False) else None


def _record(*, entity: str, entity_id: int, action: str, actor: Any, detail: dict) -> None:
    SettingsChangeEvent.objects.create(
        entity=entity, entity_id=entity_id, action=action, actor=_actor(actor), detail=detail
    )


def create_instrument(
    *, name: str, model: str, actor: Any, has_tested_importer: bool = False
) -> Instrument:
    name, model = name.strip(), model.strip()
    if not name or not model:
        raise LabConfigError("invalid_instrument", "نام و مدل دستگاه اجباری است.")
    if Instrument.objects.filter(name=name, model=model).exists():
        raise LabConfigError("duplicate_instrument", "این دستگاه با همین مدل ثبت شده است.")
    with transaction.atomic():
        instrument = Instrument.objects.create(
            name=name, model=model, has_tested_importer=has_tested_importer
        )
        _record(
            entity="instrument",
            entity_id=instrument.pk,
            action=SettingsChangeEvent.Action.CREATED,
            actor=actor,
            detail={"name": name, "model": model},
        )
    return instrument


def deactivate_instrument(*, instrument: Instrument, actor: Any, reason: str = "") -> Instrument:
    with transaction.atomic():
        instrument.is_active = False
        instrument.save(update_fields=["is_active"])
        _record(
            entity="instrument",
            entity_id=instrument.pk,
            action=SettingsChangeEvent.Action.DEACTIVATED,
            actor=actor,
            detail={"reason": reason},
        )
    return instrument


def set_importer_tested(
    *, instrument: Instrument, tested: bool, actor: Any, evidence: str = ""
) -> Instrument:
    """Marking a device import-ready requires evidence, never a default."""
    if tested and not evidence.strip():
        raise LabConfigError(
            "evidence_required", "برای «واردکنندهٔ آزموده» باید شاهد آزمون ثبت شود."
        )
    with transaction.atomic():
        instrument.has_tested_importer = tested
        instrument.save(update_fields=["has_tested_importer"])
        _record(
            entity="instrument",
            entity_id=instrument.pk,
            action=SettingsChangeEvent.Action.UPDATED,
            actor=actor,
            detail={"has_tested_importer": tested, "evidence": evidence},
        )
    return instrument


def create_run(
    *,
    instrument: Instrument,
    test_type: TestType,
    run_at,
    actor: Any,
    method_version: MethodVersion | None = None,
) -> InstrumentRun:
    if not instrument.is_active:
        raise LabConfigError("instrument_inactive", "این دستگاه غیرفعال است؛ نوبت تازه مجاز نیست.")
    if not test_type.is_active:
        raise LabConfigError("test_type_inactive", "این نوع آزمون غیرفعال است.")
    if method_version is not None and method_version.status != MethodVersion.Status.APPROVED:
        raise LabConfigError("method_not_approved", "روش متصل‌شده به نوبت باید مصوب باشد.")
    with transaction.atomic():
        run = InstrumentRun.objects.create(
            instrument=instrument,
            test_type=test_type,
            method_version=method_version,
            run_at=run_at,
            created_by=_actor(actor),
        )
        _record(
            entity="run",
            entity_id=run.pk,
            action=SettingsChangeEvent.Action.CREATED,
            actor=actor,
            detail={"instrument": instrument.pk, "test_type": test_type.pk},
        )
    return run


def attach_file(*, run: InstrumentRun, source_file: UploadedFile, actor: Any) -> UploadedFile:
    """Attach a raw file to its run; moving an attached file needs a new run, not silent rebinding."""
    if source_file.run_id and source_file.run_id != run.pk:
        raise LabConfigError(
            "file_already_attached", "این فایل قبلاً به نوبت دیگری متصل شده است."
        )
    with transaction.atomic():
        source_file.run = run
        source_file.save(update_fields=["run"])
        _record(
            entity="run",
            entity_id=run.pk,
            action=SettingsChangeEvent.Action.UPDATED,
            actor=actor,
            detail={"file": source_file.pk},
        )
    return source_file


def assign_method(*, run: InstrumentRun, method_version: MethodVersion, actor: Any) -> InstrumentRun:
    if method_version.status != MethodVersion.Status.APPROVED:
        raise LabConfigError("method_not_approved", "فقط روش مصوب به نوبت متصل می‌شود.")
    with transaction.atomic():
        run.method_version = method_version
        run.save(update_fields=["method_version"])
        _record(
            entity="run",
            entity_id=run.pk,
            action=SettingsChangeEvent.Action.UPDATED,
            actor=actor,
            detail={"method_version": method_version.pk},
        )
    return run


def add_method_element(
    *,
    method_version: MethodVersion,
    element: Element,
    unit: Unit,
    actor: Any,
    display_order: int = 0,
) -> MethodElement:
    if not element.is_active or not unit.is_active:
        raise LabConfigError("inactive_reference", "عنصر یا واحد انتخاب‌شده غیرفعال است.")
    if MethodElement.objects.filter(method_version=method_version, element=element).exists():
        raise LabConfigError(
            "duplicate_element", "این عنصر قبلاً برای همین نسخهٔ روش ثبت شده است."
        )
    with transaction.atomic():
        link = MethodElement.objects.create(
            method_version=method_version,
            element=element,
            unit=unit,
            display_order=display_order,
        )
        _record(
            entity="method_element",
            entity_id=link.pk,
            action=SettingsChangeEvent.Action.CREATED,
            actor=actor,
            detail={"method_version": method_version.pk, "element": element.symbol},
        )
    return link


def resolve_run_method(run: InstrumentRun) -> MethodVersion | None:
    """Return the approved method attached to the run, or ``None`` — no fallback."""
    method = run.method_version
    if method is None or method.status != MethodVersion.Status.APPROVED:
        return None
    return method
