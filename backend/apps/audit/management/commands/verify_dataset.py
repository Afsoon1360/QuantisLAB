"""`manage.py verify_dataset` — inspect an anonymised dataset before handover (022).

The command never edits a file. It reports identity patterns, computes one SHA-256
per file and can write a `MANIFEST.md` for the package. Any finding stops the
handover with a non-zero exit code, so a package with a real name is never handed
over by accident.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

#: Patterns that must never survive anonymisation (022 FR-002).
PATTERNS = {
    "national_id": re.compile(r"(?<!\d)\d{10}(?!\d)"),
    "phone": re.compile(r"(?:(?:\+98|0)9\d{9})"),
    "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "windows_path": re.compile(r"(?:[A-Za-z]:\\|\\\\)[^\s\"']+"),
}

TEXT_SUFFIXES = {".csv", ".txt", ".tsv", ".md", ".json"}


def _mask(value: str) -> str:
    """Show enough to find the spot, never the value itself."""
    head = value[:2]
    return f"{head}{'*' * max(len(value) - 2, 1)}"


def _text_of(path: Path) -> list[tuple[str, str]]:
    """(location, text) pairs: one per XLSX cell, one per text line."""
    if path.suffix.lower() in {".xlsx", ".xlsm"}:
        from openpyxl import load_workbook

        workbook = load_workbook(path, read_only=True, data_only=True)
        rows: list[tuple[str, str]] = []
        try:
            for sheet in workbook.worksheets:
                for row in sheet.iter_rows():
                    for cell in row:
                        if cell.value is None:
                            continue
                        rows.append(
                            (f"{sheet.title}!{cell.coordinate}", str(cell.value))
                        )
        finally:
            workbook.close()
        return rows
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError as exc:
        raise CommandError(f"فایل خوانده نشد: {path} ({exc})") from exc
    return [(f"line {index}", line) for index, line in enumerate(text.splitlines(), 1)]


def scan_text(text: str, *, names: list[str] | None = None) -> list[str]:
    """Return the pattern names found in one text value, never the match itself."""
    found: list[str] = []
    for name, pattern in PATTERNS.items():
        if pattern.search(text):
            found.append(name)
    for name in names or []:
        if name and name.casefold() in text.casefold():
            found.append(f"name:{_mask(name)}")
    return found


def verify_path(root: Path, *, names: list[str] | None = None) -> dict:
    """Scan a file or a whole folder; no file is changed."""
    files = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.is_file())
    if not files:
        raise CommandError(f"هیچ فایلی در {root} یافت نشد.")
    report = {"root": str(root), "files": [], "findings": []}
    for path in files:
        if path.name == "MANIFEST.md":
            continue
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        hits: list[dict] = []
        if path.suffix.lower() in TEXT_SUFFIXES or path.suffix.lower() in {".xlsx", ".xlsm"}:
            for location, text in _text_of(path):
                for name in scan_text(text, names=names):
                    hits.append({"file": path.name, "location": location, "pattern": name})
        report["files"].append(
            {
                "name": path.name,
                "size_bytes": len(data),
                "sha256": digest,
                "findings": hits,
            }
        )
        report["findings"].extend(hits)
    report["clean"] = not report["findings"]
    return report


def write_manifest(report: dict, target: Path) -> Path:
    """Write the content list and checksums of the package (022 T006)."""
    stamp = timezone.localtime().strftime("%Y-%m-%d %H:%M")
    lines = [
        "# MANIFEST — anonymised test dataset",
        "",
        f"Generated: {stamp}",
        f"Source: `{report['root']}`",
        f"Clean: {'yes' if report['clean'] else 'NO — do not hand over'}",
        "",
        "| File | Size (bytes) | SHA-256 | Findings |",
        "|---|---|---|---|",
    ]
    for item in report["files"]:
        lines.append(
            f"| `{item['name']}` | {item['size_bytes']} | `{item['sha256']}` | "
            f"{len(item['findings'])} |"
        )
    lines.append("")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines), encoding="utf-8")
    return target


class Command(BaseCommand):
    help = "Check an anonymised dataset for identity patterns and write its checksums."

    def add_arguments(self, parser):
        parser.add_argument("--path", dest="path", required=True)
        parser.add_argument(
            "--names",
            dest="names",
            default=None,
            help="Text file with one real name per line to search for.",
        )
        parser.add_argument("--write-manifest", dest="manifest", default=None)

    def handle(self, *args, **options):
        root = Path(options["path"])
        if not root.exists():
            raise CommandError(f"مسیر داده یافت نشد: {root}")
        names: list[str] = []
        if options.get("names"):
            names_file = Path(options["names"])
            if not names_file.exists():
                raise CommandError(f"فایل نام‌ها یافت نشد: {names_file}")
            names = [
                line.strip()
                for line in names_file.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
        report = verify_path(root, names=names)
        for item in report["files"]:
            self.stdout.write(f"{item['name']}\t{item['sha256']}\t{len(item['findings'])}")
        for hit in report["findings"]:
            self.stdout.write(f"FINDING {hit['file']} {hit['location']} {hit['pattern']}")
        if options.get("manifest"):
            target = write_manifest(report, Path(options["manifest"]))
            self.stdout.write(f"Manifest written: {target}")
        if not report["clean"]:
            raise CommandError(
                f"{len(report['findings'])} یافتهٔ هویتی در بسته پیدا شد؛ تحویل مجاز نیست."
            )
        self.stdout.write("پاک: هیچ الگوی هویتی پیدا نشد.")
