"""Element order and export columns (006 T003).

The order is data, taken from ``procced.xlsx``; it is not hard-coded into the writer.
These 27 elements are the baseline order of the reference template and any change
creates a new :class:`ExportTemplate` version.
"""
from __future__ import annotations

ELEMENT_ORDER = (
    "Ag", "Al", "As", "B", "Ba", "Be", "Ca", "Cd", "Co", "Cr",
    "Cu", "Fe", "K", "Li", "Mg", "Mn", "Mo", "Na", "Ni", "P",
    "Pb", "S", "Sb", "Se", "Si", "Sn", "Zn",
)

CUSTOMER_COLUMNS = ("Seq.", "Sample NO.", "Lab. NO.")
INTERNAL_EXTRA_COLUMNS = (
    "QC",
    "Correction",
    "Method version",
    "Source cell",
    "Limit status",
    "Uncertainty",
    # 016 FR-007: which reading and which dilution the reported value came from;
    # empty when no retest cycle recorded one, never a guessed row.
    "Reading source",
    "Dilution",
)

CUSTOMER_SHEET = "Report"
INTERNAL_SHEET = "Internal review"

REPORT_NOTE = "حد گزارش فعلی"


def default_element_order() -> list[str]:
    return list(ELEMENT_ORDER)


__all__ = [
    "CUSTOMER_COLUMNS",
    "CUSTOMER_SHEET",
    "ELEMENT_ORDER",
    "INTERNAL_EXTRA_COLUMNS",
    "INTERNAL_SHEET",
    "REPORT_NOTE",
    "default_element_order",
]
