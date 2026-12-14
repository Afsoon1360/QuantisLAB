# Tasks: گزارش PDF رسمی

**Feature**: `specs/021-official-pdf-and-amendments` | **Tests**: انجام‌شده (۱۵ تست) | **A-cases**: A14, A31 (نسخه‌بندی گزارش در ۰۰۶)

## Phase 1 — Setup

- [x] T001 ارزیابی دو کتابخانهٔ PDF با فونت فارسی و RTL و ثبت انتخاب در `requirements.in` — `reportlab==4.4.4` + `arabic-reshaper==3.0.0` + `python-bidi==0.6.6`؛ هر سه خالص پایتون و بدون شبکه. جایگزین‌ها: `fpdf2` (شکل‌دهی فارسی ندارد و همان دو بسته را هم لازم دارد) و `weasyprint` (وابستگی GTK روی Windows؛ رد شد).
- [x] T002 [P] ایجاد `backend/tests/reporting/test_pdf_output.py`
- [x] T003 افزودن مسیر `api/reports/{id}/pdf` به `apps/reporting/api/urls.py` — `reports/<pk>/pdf/` و `reports/pdf/<pk>/download/`

## Phase 2 — Foundational

- [x] T004 مدل `PdfTemplate` (سربرگ، فونت، چیدمان، نسخه، وضعیت) — `reporting/models.py`؛ قالب رسمی بدون تأییدکننده ذخیره نمی‌شود و قالب رسمی ویرایش نمی‌شود
- [x] T005 مدل `PdfReport` با ارجاع به `ReportVersion` (پلن ۰۰۶)، فایل، هش، صادرکننده، زمان — به‌همراه `page_count` و `is_official`
- [x] T006 مهاجرت `makemigrations reporting` و بازبینی — `0003_reportdownloadevent_file_kind_pdftemplate_pdfreport_and_more.py`
- [x] T007 [P] تست: نبود فونت/قالب → خطای روشن و بدون فایل ناقص — `test_missing_font_stops_the_render` (کد `font_missing`، صفر `PdfReport`)

## Phase 3 — US1: PDF رسمی (P1)

- [x] T008 [US1] سرویس `render_pdf(report_version, template)` با فونت محلی — `apps/reporting/services/pdf.py`؛ فونت `Vazirmatn-Regular.ttf` در `apps/reporting/assets/` با مجوز OFL
- [x] T009 [US1] API تولید PDF با مجوز و ثبت رویداد — `POST /api/reporting/reports/<pk>/pdf/` با `CanApproveVersion`
- [x] T010 [US1] مسدودسازی نتایج/نسخه‌های تأییدنشده در PDF — `report_not_published` و `no_approved_results`
- [x] T011 [P] [US1] تست: متن فارسی و شناسه‌های LTR درست رندر می‌شوند — `test_persian_text_is_shaped_with_presentation_forms` و `test_pdf_is_built_with_the_local_font` (فونت در فایل جاسازی شده)

## Phase 4 — US2: هش، دانلود و ثبات نسخه (P1)

- [x] T012 [US2] ثبت هش SHA-256 و نام صادرکننده برای هر PDF
- [x] T013 [US2] دانلود با بررسی مجوز و رویداد (بدون افشای مسیر سرور) — `ReportDownloadEvent` با `file_kind=pdf`
- [x] T014 [P] [US2] تست: PDF نسخهٔ ۱ پس از انتشار نسخهٔ ۲ بدون تغییر و با همان هش — `test_old_pdf_keeps_its_hash_after_a_new_revision` و `test_second_call_returns_the_same_stored_pdf`
- [x] T015 [US2] دکمهٔ «PDF رسمی» و فهرست نسخه‌ها در `frontend/src/pages/reports/PdfExportButton.tsx`

## Phase 5 — Polish

- [x] T016 اجرای `pytest tests/reporting -q` و `npm run build` و ثبت نتیجه — ۱۵ تست PDF پاس؛ `pytest tests -q` → ۴۸۲ passed؛ build فرانت موفق
- [x] T017 ثبت Q21 (قالب/امضا) در `docs/SCIENTIFIC_DECISIONS_PENDING_FA.md` — بخش ۱۶ با Q44
- [x] T018 به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` و `WORK_LOG.md` — بخش ۳۳

## Dependencies

`T001–T007` → `T008–T011` → `T012–T015` → `T016–T018`

**وابستگی بیرونی:** ۰۰۶ (نسخهٔ گزارش و خروجی XLSX)، ۰۱۴ (صفحهٔ گزارش)، ۰۱۵ (سیاست اعداد).

## Parallel Examples

- T002، T007، T011، T014 مستقل → موازی.

## MVP

US1 + US2: PDF فارسی با هش و دانلود مجاز؛ تکمیل تحویل گزارش بدون تکرار نسخه‌بندی ۰۰۶.
