"""022 — the dataset checker finds identity patterns and writes checksums."""
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from openpyxl import Workbook

from apps.audit.management.commands.verify_dataset import scan_text, verify_path

pytestmark = pytest.mark.django_db


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def test_clean_package_has_no_findings(tmp_path):
    _write(tmp_path / "sample.csv", "element,value\nCu,1.20\nZn,<0.01\n")

    report = verify_path(tmp_path)

    assert report["clean"] is True
    assert report["files"][0]["sha256"] == hashlib.sha256(
        (tmp_path / "sample.csv").read_bytes()
    ).hexdigest()


def test_identity_patterns_are_found_and_masked(tmp_path):
    _write(
        tmp_path / "leaky.csv",
        "name,bringer,phone,ref\n"
        "x,09121234567,C:\\Users\\realperson\\run.xlsx,a@b.example\n"
        "national,0012345678,,",
    )

    report = verify_path(tmp_path)

    found = {hit["pattern"] for hit in report["findings"]}
    assert report["clean"] is False
    assert {"phone", "windows_path", "email", "national_id"} <= found


def test_real_names_are_searched_from_a_list(tmp_path):
    _write(tmp_path / "note.txt", "این فایل توسط پرویز آزمایشی ساخته شد.")
    names = _write(tmp_path.parent / "names.txt", "پرویز آزمایشی\n")

    report = verify_path(tmp_path, names=["پرویز آزمایشی"])

    assert report["clean"] is False
    assert any(hit["pattern"].startswith("name:") for hit in report["findings"])
    assert names.exists()


def test_xlsx_cells_are_scanned(tmp_path):
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["Sample Id", "Bringer"])
    sheet.append(["s1", "09129999999"])
    workbook.save(tmp_path / "synthetic-identity.xlsx")

    report = verify_path(tmp_path)

    assert report["clean"] is False
    assert report["findings"][0]["location"].startswith("Sheet!")


def test_manifest_records_every_hash(tmp_path):
    _write(tmp_path / "a.csv", "x\n1\n")
    _write(tmp_path / "b.csv", "y\n2\n")
    manifest = tmp_path / "MANIFEST.md"

    call_command("verify_dataset", "--path", str(tmp_path), "--write-manifest", str(manifest))

    text = manifest.read_text(encoding="utf-8")
    for name in ("a.csv", "b.csv"):
        digest = hashlib.sha256((tmp_path / name).read_bytes()).hexdigest()
        assert digest in text
    assert "Clean: yes" in text


def test_command_stops_on_any_finding(tmp_path):
    _write(tmp_path / "leaky.txt", "09121234567")

    with pytest.raises(CommandError):
        call_command("verify_dataset", "--path", str(tmp_path))


def test_scan_text_returns_pattern_names_only():
    hits = scan_text("09991234567")

    assert hits == ["phone"]
