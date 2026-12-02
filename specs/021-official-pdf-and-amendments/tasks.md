# Tasks: گزارش PDF رسمی

**Feature**: `specs/021-official-pdf-and-amendments` | **Tests**: درخواست‌شده | **A-cases**: A14, A31 (نسخه‌بندی گزارش در ۰۰۶)

## Phase 1 — Setup

- [ ] T001 ارزیابی دو کتابخانهٔ PDF با فونت فارسی و RTL و ثبت انتخاب در `requirements.in`
- [ ] T002 [P] ایجاد `backend/tests/reporting/test_pdf_output.py`
- [ ] T003 افزودن مسیر `api/reports/{id}/pdf` به `apps/reporting/api/urls.py`

## Phase 2 — Foundational

- [ ] T004 مدل `PdfTemplate` (سربرگ، فونت، چیدمان، نسخه، وضعیت)
- [ ] T005 مدل `PdfReport` با ارجاع به `ReportVersion` (پلن ۰۰۶)، فایل، هش، صادرکننده، زمان
- [ ] T006 مهاجرت `makemigrations reporting` و بازبینی
- [ ] T007 [P] تست: نبود فونت/قالب → خطای روشن و بدون فایل ناقص

## Phase 3 — US1: PDF رسمی (P1)

- [ ] T008 [US1] سرویس `render_pdf(report_version, template)` با فونت محلی
- [ ] T009 [US1] API تولید PDF با مجوز و ثبت رویداد
- [ ] T010 [US1] مسدودسازی نتایج/نسخه‌های تأییدنشده در PDF
- [ ] T011 [P] [US1] تست: متن فارسی و شناسه‌های LTR درست رندر می‌شوند

## Phase 4 — US2: هش، دانلود و ثبات نسخه (P1)

- [ ] T012 [US2] ثبت هش SHA-256 و نام صادرکننده برای هر PDF
- [ ] T013 [US2] دانلود با بررسی مجوز و رویداد (بدون افشای مسیر سرور)
- [ ] T014 [P] [US2] تست: PDF نسخهٔ ۱ پس از انتشار نسخهٔ ۲ بدون تغییر و با همان هش
- [ ] T015 [US2] دکمهٔ «PDF رسمی» و فهرست نسخه‌ها در `frontend/src/pages/reports/PdfExportButton.tsx`

## Phase 5 — Polish

- [ ] T016 اجرای `pytest tests/reporting -q` و `npm run build` و ثبت نتیجه
- [ ] T017 ثبت Q21 (قالب/امضا) در `docs/SCIENTIFIC_DECISIONS_PENDING_FA.md`
- [ ] T018 به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` و `WORK_LOG.md`

## Dependencies

`T001–T007` → `T008–T011` → `T012–T015` → `T016–T018`

**وابستگی بیرونی:** ۰۰۶ (نسخهٔ گزارش و خروجی XLSX)، ۰۱۴ (صفحهٔ گزارش)، ۰۱۵ (سیاست اعداد).

## Parallel Examples

- T002، T007، T011، T014 مستقل → موازی.

## MVP

US1 + US2: PDF فارسی با هش و دانلود مجاز؛ تکمیل تحویل گزارش بدون تکرار نسخه‌بندی ۰۰۶.
