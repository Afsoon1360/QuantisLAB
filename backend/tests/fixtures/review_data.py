"""Synthetic review fixtures: one instrument run with several verdicts (013).

Every value is invented and every file name says so. No laboratory file or person
identifier is involved; these rows exist only to exercise the review surface.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from decimal import Decimal

from django.utils import timezone

from apps.engine.corrections import ConversionType
from apps.engine.models import (
    CalculationTrace,
    CorrectionApplication,
    QcEvaluation,
    ResultValue,
)
from apps.engine.qc_kinds import QcKind
from apps.imports.models import MeasuredValue, RunReading, UploadedFile
from apps.imports.parser.constants import KIND_SAMPLE
from apps.labconfig.models import Instrument, InstrumentRun, TestType
from apps.reporting.models import ResultVersion
from apps.rules.models import MethodVersion
from tests.fixtures.hypothetical_rules import build_method

SHEET = "Conc. in Sample Units"


@dataclass
class ReviewRun:
    run: InstrumentRun
    source_file: UploadedFile
    method: MethodVersion
    accepted: ResultValue
    warned: ResultValue
    less_than: ResultValue
    retest: ResultValue

    @property
    def url(self) -> str:
        return f"/api/reporting/runs/{self.run.pk}/results/"


def _add_measured(
    source: UploadedFile,
    *,
    element: str,
    raw_text: str,
    value_state: str,
    numeric: str | None,
    row: int,
    wavelength: str,
    sample_id: str,
    unit: str = "mg/L",
) -> tuple[RunReading, MeasuredValue]:
    reading = RunReading.objects.create(
        source_file=source,
        sheet=SHEET,
        row_number=row,
        sequence_no=row,
        raw_sample_id=sample_id,
        kind=KIND_SAMPLE,
    )
    measured = MeasuredValue.objects.create(
        reading=reading,
        element=element,
        wavelength_nm=Decimal(wavelength),
        unit=unit,
        active_header=f"{element} {wavelength} ({unit})",
        raw_text=raw_text,
        numeric_value=Decimal(numeric) if numeric is not None else None,
        value_state=value_state,
        source_sheet=SHEET,
        source_row=row,
        source_column=3,
        source_cell=f"C{row}",
    )
    return reading, measured


def _qc(source, element: str, verdict: str) -> QcEvaluation:
    return QcEvaluation.objects.create(
        source_file=source,
        element=element,
        qc_kind=QcKind.RECOVERY,
        qc_type="crm",
        observed=Decimal("9.60"),
        reference=Decimal("10.00"),
        value=Decimal("96"),
        unit="mg/L",
        status=verdict,
        detail={"synthetic": True, "note": "دادهٔ ساختگی آزمون"},
    )


def _result(
    source,
    reading,
    measured,
    method,
    *,
    status: str,
    qc,
    raw: str | None,
    official: str | None,
) -> ResultValue:
    return ResultValue.objects.create(
        source_file=source,
        reading=reading,
        measured_value=measured,
        element=measured.element,
        method_version=method,
        qc_evaluation=qc,
        execution_mode="off",
        raw_value=Decimal(raw) if raw is not None else None,
        proposed_value=None,
        official_value=Decimal(official) if official is not None else None,
        unit=measured.unit,
        status=status,
        note="",
    )


def make_review_run() -> ReviewRun:
    """Build one run: accepted row, warned row, ``<0.01`` row and a retest row."""
    token = uuid.uuid4().hex[:8]
    instrument = Instrument.objects.create(
        name=f"Synthetic ICP {token}", model="SYN-model", has_tested_importer=True
    )
    test_type = TestType.objects.create(code=f"SYN-{token}", name="آزمون ساختگی")
    method = build_method(
        method_code=f"REV-{token}",
        status=MethodVersion.Status.APPROVED,
        execution_mode="off",
    )
    run = InstrumentRun.objects.create(
        instrument=instrument,
        test_type=test_type,
        method_version=method,
        run_at=timezone.now(),
    )
    source = UploadedFile.objects.create(
        original_filename=f"synthetic-review-{token}.xlsx",
        sha256=token.ljust(64, "0"),
        storage_path=f"/tmp/synthetic-review-{token}.xlsx",
        size_bytes=2048,
        run=run,
    )

    accepted_qc = _qc(source, "Cu", QcEvaluation.Status.ACCEPTED)
    rejected_qc = _qc(source, "Zn", QcEvaluation.Status.REJECTED)

    cu_reading, cu_measured = _add_measured(
        source,
        element="Cu",
        raw_text="9.80",
        value_state="numeric",
        numeric="9.80",
        row=2,
        wavelength="324.754",
        sample_id="synthetic-1",
    )
    zn_reading, zn_measured = _add_measured(
        source,
        element="Zn",
        raw_text="0.42",
        value_state="numeric",
        numeric="0.42",
        row=3,
        wavelength="206.200",
        sample_id="synthetic-1",
    )
    pb_reading, pb_measured = _add_measured(
        source,
        element="Pb",
        raw_text="<0.01",
        value_state="less_than",
        numeric=None,
        row=4,
        wavelength="220.353",
        sample_id="synthetic-2",
    )
    cd_reading, cd_measured = _add_measured(
        source,
        element="Cd",
        raw_text="55.10",
        value_state="numeric",
        numeric="55.10",
        row=5,
        wavelength="228.802",
        sample_id="synthetic-3",
    )

    accepted = _result(
        source,
        cu_reading,
        cu_measured,
        method,
        status=ResultValue.Status.OK,
        qc=accepted_qc,
        raw="9.80",
        official="9.80",
    )
    warned = _result(
        source,
        zn_reading,
        zn_measured,
        method,
        status=ResultValue.Status.NEEDS_REVIEW,
        qc=rejected_qc,
        raw="0.42",
        official="0.42",
    )
    less_than = _result(
        source,
        pb_reading,
        pb_measured,
        method,
        status=ResultValue.Status.NEEDS_REVIEW,
        qc=None,
        raw=None,
        official=None,
    )
    retest = _result(
        source,
        cd_reading,
        cd_measured,
        method,
        status=ResultValue.Status.RETEST_OR_DILUTION_REQUIRED,
        qc=None,
        raw="55.10",
        official="55.10",
    )

    ResultVersion.objects.create(
        result=accepted,
        version_no=1,
        value=accepted.official_value,
        unit="mg/L",
        status=ResultVersion.Status.DRAFT,
        reason="ثبت اولیهٔ ساختگی",
    )
    ResultVersion.objects.create(
        result=warned,
        version_no=1,
        value=warned.official_value,
        unit="mg/L",
        status=ResultVersion.Status.DRAFT,
        reason="ثبت اولیهٔ ساختگی",
    )

    CalculationTrace.objects.create(
        result=accepted,
        step_no=1,
        label="مقدار خام از سلول",
        input_value=None,
        output_value=Decimal("9.80"),
        detail={"source_cell": "C2", "raw_text": "9.80"},
    )
    CalculationTrace.objects.create(
        result=accepted,
        step_no=2,
        label="پیشنهاد بدون تبدیل (حالت خاموش)",
        input_value=Decimal("9.80"),
        output_value=Decimal("9.80"),
        detail={"execution_mode": "off", "conversion": ConversionType.NONE},
    )
    CorrectionApplication.objects.create(
        result=accepted,
        conversion=ConversionType.NONE,
        status=CorrectionApplication.Status.REFUSED,
        input_value=Decimal("9.80"),
        output_value=None,
        reason="execution_mode_off",
        detail={"synthetic": True},
    )

    return ReviewRun(
        run=run,
        source_file=source,
        method=method,
        accepted=accepted,
        warned=warned,
        less_than=less_than,
        retest=retest,
    )
