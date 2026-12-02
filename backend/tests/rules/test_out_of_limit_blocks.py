"""A06 — a failed QC blocks publication; nothing is multiplied to make it pass."""
from __future__ import annotations

import pytest

from apps.rules import services

pytestmark = pytest.mark.django_db


def test_failed_qc_blocks_publication_without_auto_correction():
    result = services.publication_allowed(
        [{"verdict": "review", "note": "بازیابی ۷۴٪ خارج از حد نسخهٔ روش است."}]
    )

    assert result["allowed"] is False
    assert result["blocking_count"] == 1
    assert result["auto_correction_applied"] is False
    assert "بازیابی" in result["reasons"][0]


def test_reference_missing_also_blocks():
    result = services.publication_allowed([{"verdict": "reference_missing"}])

    assert result["allowed"] is False
    assert result["auto_correction_applied"] is False


def test_passing_qc_allows_publication_without_touching_values():
    result = services.publication_allowed([{"verdict": "pass"}])

    assert result["allowed"] is True
    assert result["blocking_count"] == 0
    assert result["auto_correction_applied"] is False


def test_no_hidden_acceptance_threshold_in_the_service_layer():
    """No constant percentage exists anywhere in the rules package."""
    import pathlib

    import apps.rules

    package = pathlib.Path(apps.rules.__file__).parent
    sources = "\n".join(
        path.read_text(encoding="utf-8") for path in package.rglob("*.py")
    )

    for forbidden in ("DEFAULT_THRESHOLD", "0.20", "20 %", "20%"):
        assert forbidden not in sources
