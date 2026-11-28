"""Synthetic, clearly-labelled test workbook.

Every value here is invented for structural tests. It is **not** a laboratory result and
must never be presented as one (spec v2.1 §19, AGENTS.md invariants). The real
`source.xlsx` is not in the repository and must only be used after anonymisation and
explicit authorisation.
"""
from __future__ import annotations

import io

from openpyxl import Workbook

SYNTHETIC_LABEL = "SYNTHETIC TEST DATA - NOT A LABORATORY RESULT / دادهٔ ساختگی آزمون"

DEVICE_HEADERS = [
    "Sample Id",
    "R",
    "Acquisition Time",
    "QC Status",
    "Dataset File",
    "Method File",
]

BLOCK1_HEADERS = [
    "Al 396.153 (wt%)",
    "Ag 328.068 (ppm)",
    "Al 308.215 (wt%)",
    "Cd 228.802 (ppm)",
    "Pb 220.353 (ppm)",
    "Zn 213.856 (ppm)",
]

BLOCK2_HEADERS = ["Ca 317.933 (ppm)", "Ca 393.366 (ppm)", "Fe 259.940 (mg/L)"]

EMPTY_SHEETS = (
    "Conc. in Calib Units RSDs",
    "Conc. in Sample Units RSDs",
    "Internal Standards",
    "Calibration Curves",
    "QC",
)


def _corrected_intensities(ws) -> None:
    ws.append([SYNTHETIC_LABEL])
    ws.append(DEVICE_HEADERS + BLOCK1_HEADERS)
    ws.append([])
    ws.append(["Cal", 1, "2026-11-01 08:00", "0", "synthetic-dataset", "synthetic-method",
               1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
    ws.append(["ncs5", 1, "2026-11-01 08:05", "276", "synthetic-dataset", "synthetic-method",
               5.9362, 0.11, 6.6308, 0.0, 0.05, 0.02])
    ws.append(["ncs5", 2, "2026-11-01 08:10", "276", "synthetic-dataset", "synthetic-method",
               6.4107, 0.12, 6.4107, 0, 0.06, 0.03])
    ws.append(["s1", 1, "2026-11-01 08:15", "276", "synthetic-dataset", "synthetic-method",
               "<0.01", ">20", "n.a.", -0.5, 0, None])
    ws.append([])
    ws.append(["Sample Id", "Acquisition Time"] + BLOCK2_HEADERS)
    ws.append(["s1", "2026-11-01 08:20", 12.5, 12.7, 0.8])
    ws.append(["ncs5", "2026-11-01 08:25", 13.1, 13.0, 0.9])


def _rsd_sheet(ws) -> None:
    ws.append([SYNTHETIC_LABEL])
    ws.append(["Sample Id", "Acquisition Time", "Al 396.153 (%)", "Ag 328.068 (%)", "Ca 317.933 (%)"])
    ws.append(["s1", "2026-11-01 08:15", 0.4, 0.6, 0.5])


def _calib_units_sheet(ws) -> None:
    ws.append([SYNTHETIC_LABEL])
    ws.append(["Sample Id", "Acquisition Time", "Al 396.153 (wt%)", "Ca 393.366 (ppm)", "Fe 259.940 (mg/L)"])
    ws.append(["s1", "2026-11-01 08:15", 5.1, 12.9, 0.75])


def _sample_units_headers_only(ws) -> None:
    ws.append([SYNTHETIC_LABEL])
    ws.append(["Sample Id", "Al 396.153 (wt%)", "Ca 393.366 (ppm)", "Fe 259.940 (mg/L)"])


def build_synthetic_workbook(*, drop_sheets: tuple[str, ...] = ()) -> Workbook:
    """Build the labelled nine-sheet workbook used by the structural tests."""
    workbook = Workbook()
    first = workbook.active
    first.title = "Corrected Intensities"
    _corrected_intensities(first)

    workbook.create_sheet("Corrected Intensities RSDs")
    _rsd_sheet(workbook["Corrected Intensities RSDs"])

    workbook.create_sheet("Conc. in Calib Units")
    _calib_units_sheet(workbook["Conc. in Calib Units"])

    workbook.create_sheet("Conc. in Calib Units RSDs")
    workbook.create_sheet("Conc. in Sample Units")
    _sample_units_headers_only(workbook["Conc. in Sample Units"])
    workbook.create_sheet("Conc. in Sample Units RSDs")
    workbook.create_sheet("Internal Standards")
    workbook.create_sheet("Calibration Curves")
    workbook.create_sheet("QC")

    for name in drop_sheets:
        if name in workbook.sheetnames:
            del workbook[name]

    return workbook


def synthetic_xlsx_bytes(*, drop_sheets: tuple[str, ...] = ()) -> bytes:
    buffer = io.BytesIO()
    build_synthetic_workbook(drop_sheets=drop_sheets).save(buffer)
    return buffer.getvalue()
