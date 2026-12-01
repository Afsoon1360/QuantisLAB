"""Recognition of measurement header cells such as ``Al 396.153 (wt%)``.

The instrument export repeats its header row in the middle of a sheet and the active
header may name different elements / wavelengths (spec v2.1 §2.1, acceptance A02).
Every value must be attached to the header of *its own block*; therefore header
recognition is a pure function of the cell text and blocks are detected by counting
recognised header cells in a row.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

# element symbol, wavelength in nm, optional unit in parentheses
_HEADER_RE = re.compile(
    r"^\s*(?P<element>[A-Z][a-z]?)\s+"
    r"(?P<wavelength>\d{1,4}(?:\.\d{1,5})?)\s*"
    r"(?:\(\s*(?P<unit>[^()]+?)\s*\))?\s*$"
)


@dataclass(frozen=True)
class HeaderInfo:
    """Active measurement header of one column in one block."""

    element: str
    wavelength_nm: Decimal
    unit: str | None
    raw_text: str


def parse_header(raw: Any) -> HeaderInfo | None:
    """Return header information, or ``None`` when the cell is not a measurement header."""
    if not isinstance(raw, str):
        return None
    match = _HEADER_RE.match(raw)
    if not match:
        return None
    unit = match.group("unit")
    return HeaderInfo(
        element=match.group("element"),
        wavelength_nm=Decimal(match.group("wavelength")),
        unit=unit.strip() if unit else None,
        raw_text=raw.strip(),
    )
