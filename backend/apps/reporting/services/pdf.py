"""Official Persian PDF of an issued report version (021).

Rules kept here:
* only an already published :class:`ReportVersion` is rendered — the PDF never
  creates or edits a report version;
* only approved result versions reach the page;
* the Persian text is shaped locally with a bundled font, so no network is used;
* the rendered file is stored once with its SHA-256 and is never rewritten.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import arabic_reshaper
from bidi.algorithm import get_display
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from ..models import PdfReport, PdfTemplate, ReportVersion
from .exporter import _approved_versions
from .formatting import format_result
from .storage import save_report_file, sha256_bytes

FONT_NAME = "Vazirmatn"
FONT_FILE = Path(__file__).resolve().parent.parent / "assets" / "Vazirmatn-Regular.ttf"
DRAFT_LABEL = "پیش‌نویس — بدون قالب رسمی"
OFFICIAL_LABEL = "گزارش رسمی"


class PdfError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def font_file() -> Path:
    """The local TTF; a configured path wins, the bundled Vazirmatn is the default."""
    configured = getattr(settings, "REPORT_PDF_FONT_FILE", "") or ""
    return Path(configured) if configured else FONT_FILE


def ensure_font() -> None:
    """Register the TTF once; a missing file is a clear error, never a broken PDF."""
    path = font_file()
    if not path.exists():
        raise PdfError(
            "font_missing",
            "فونت فارسی محلی برای PDF یافت نشد؛ فایل ساخته نشد. مسیر فونت را بررسی کنید.",
        )
    if FONT_NAME not in pdfmetrics.getRegisteredFontNames():
        try:
            pdfmetrics.registerFont(TTFont(FONT_NAME, str(path)))
        except Exception as exc:  # a broken font file must stop the render
            raise PdfError(
                "font_invalid", "فونت فارسی محلی خوانده نشد؛ PDF ساخته نشد."
            ) from exc


def shape(text: str) -> str:
    """Shape Persian/Arabic letters and order them right-to-left for reportlab."""
    value = (text or "").strip()
    if not value:
        return ""
    return get_display(arabic_reshaper.reshape(value))


def _style(size: int, *, leading: int | None = None, bold: bool = False) -> ParagraphStyle:
    return ParagraphStyle(
        name=f"fa-{size}-{int(bold)}",
        fontName=FONT_NAME,
        fontSize=size,
        leading=leading or size + 4,
        alignment=TA_RIGHT,
        wordWrap="RTL",
    )


def _jalali(moment) -> str:
    import jdatetime

    local = timezone.localtime(moment)
    return jdatetime.datetime.fromgregorian(datetime=local).strftime("%Y/%m/%d")


def _template_for(template: PdfTemplate | None) -> PdfTemplate | None:
    if template is not None:
        return template
    return (
        PdfTemplate.objects.filter(name="official", is_official=True)
        .order_by("-version")
        .first()
    )


def _header(report: ReportVersion, template: PdfTemplate | None, title_style, small_style):
    title = template.title if template is not None else "گزارش نتایج آزمایشگاه"
    subtitle = template.subtitle if template is not None else ""
    label = OFFICIAL_LABEL if template is not None and template.is_official else DRAFT_LABEL
    issuer = getattr(report.issued_by, "username", "") or "—"
    rows = [
        [Paragraph(shape(title), title_style), Paragraph(shape(title), title_style)],
    ]
    table = Table(rows, colWidths=[130 * mm, 130 * mm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eeeeee")),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.grey),
            ]
        )
    )
    lines = [table, Spacer(1, 4 * mm)]
    if subtitle:
        lines.append(Paragraph(shape(subtitle), small_style))
    lines.append(
        Paragraph(
            shape(f"شمارهٔ گزارش: {report.report_number}   نسخه: {report.revision}"),
            small_style,
        )
    )
    lines.append(
        Paragraph(
            shape(f"صادرکننده: {issuer}   تاریخ: {_jalali(report.created_at)}"),
            small_style,
        )
    )
    lines.append(Paragraph(shape(f"وضعیت برگه: {label}"), small_style))
    lines.append(Spacer(1, 5 * mm))
    return lines


def _sample_block(sample_label: str, versions: list, *, internal: bool):
    """One sample: a small table of element, value and unit, newest approved value."""
    heading = Paragraph(shape(sample_label), _style(10, bold=True))
    head = ["عنصر", "مقدار", "واحد"]
    if internal:
        head.append("وضعیت حد")
    rows = [head]
    for version in versions:
        display = format_result(
            version.value,
            method=version.result.method_version,
            element=version.result.element,
        )
        row = [
            version.result.element,
            display["text"] or "—",
            version.unit or "—",
        ]
        if internal:
            row.append(display["limit_status"] or "—")
        rows.append(row)
    table = Table(rows, colWidths=[35 * mm, 45 * mm, 30 * mm] + ([40 * mm] if internal else []))
    table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), FONT_NAME),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f5f5f5")),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                ("ALIGN", (1, 1), (1, -1), "CENTER"),
            ]
        )
    )
    return [heading, Spacer(1, 2 * mm), table, Spacer(1, 6 * mm)]


def render_pdf(
    report: ReportVersion,
    *,
    template: PdfTemplate | None = None,
    internal: bool | None = None,
) -> tuple[bytes, int]:
    """Return the PDF bytes and its page count; nothing is stored here."""
    import io

    from reportlab.pdfgen import canvas as _canvas

    if report.status != ReportVersion.Status.PUBLISHED:
        raise PdfError(
            "report_not_published",
            "PDF رسمی فقط از نسخهٔ منتشرشدهٔ گزارش ساخته می‌شود.",
        )
    versions = _approved_versions(report.result_set)
    if not versions:
        raise PdfError(
            "no_approved_results",
            "هیچ نتیجهٔ تأییدشده‌ای در این گزارش نیست؛ PDF رسمی ساخته نمی‌شود.",
        )
    ensure_font()
    chosen = _template_for(template)
    show_internal = (
        internal if internal is not None else report.kind == ReportVersion.Kind.INTERNAL
    )

    by_sample: dict[str, list] = {}
    for version in versions:
        by_sample.setdefault(version.result.reading.raw_sample_id, []).append(version)

    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=12 * mm,
        rightMargin=12 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm,
        title=f"{report.report_number} r{report.revision}",
    )
    title_style = _style(15, leading=22, bold=True)
    small_style = _style(9)
    story = _header(report, chosen, title_style, small_style)
    first = True
    for index, (raw_id, rows) in enumerate(by_sample.items()):
        if not first and index % 3 == 0:
            story.append(PageBreak())
        story.extend(_sample_block(f"نمونه: {raw_id}", rows, internal=show_internal))
        first = False
    footer_note = chosen.footer_note if chosen is not None else ""
    if footer_note:
        story.append(Paragraph(shape(footer_note), small_style))

    def _on_page(canv: _canvas.Canvas, doc) -> None:
        canv.saveState()
        canv.setFont(FONT_NAME, 7)
        label = OFFICIAL_LABEL if chosen is not None and chosen.is_official else DRAFT_LABEL
        canv.drawRightString(
            landscape(A4)[0] - 12 * mm, 7 * mm, shape(f"{report.report_number} — {label}")
        )
        canv.drawString(12 * mm, 7 * mm, f"{report.report_number} r{report.revision} — {doc.page}")
        canv.restoreState()

    document.build(story, onFirstPage=_on_page, onLaterPages=_on_page)
    data = buffer.getvalue()
    page_count = data.count(b"/Type /Page") - data.count(b"/Type /Pages")
    return data, max(page_count, 1)


def issue_pdf(
    report: ReportVersion,
    *,
    actor: Any = None,
    template: PdfTemplate | None = None,
) -> PdfReport:
    """Render once and keep the file; a second call returns the stored PDF unchanged."""
    existing = (
        PdfReport.objects.filter(report_version=report).order_by("id").first()
    )
    if existing is not None and existing.file_path and Path(existing.file_path).exists():
        return existing
    data, pages = render_pdf(report, template=template)
    chosen = _template_for(template)
    official = chosen is not None and chosen.is_official
    name = f"{report.report_number}-r{report.revision}-{report.kind}.pdf"
    path, _digest = save_report_file(data, name=name)
    with transaction.atomic():
        return PdfReport.objects.create(
            report_version=report,
            template=chosen,
            file_name=name,
            file_path=str(path),
            file_sha256=sha256_bytes(data),
            page_count=pages,
            is_official=official,
            issued_by=actor if getattr(actor, "is_authenticated", False) else None,
        )


__all__ = [
    "DRAFT_LABEL",
    "FONT_FILE",
    "FONT_NAME",
    "OFFICIAL_LABEL",
    "PdfError",
    "ensure_font",
    "font_file",
    "issue_pdf",
    "render_pdf",
    "shape",
]
