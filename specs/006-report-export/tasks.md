# Tasks: نتیجهٔ نسخه‌دار و خروجی XLSX

**Feature**: `specs/006-report-export` | **Tests**: درخواست‌شده | **A-cases**: A14, A19, A25, A31

**وضعیت اجرا (۲ دسامبر ۲۰۲۶)**: ۲۳/۲۴ تسک انجام شد؛ تنها T024 (تأیید قالب گزارش توسط مسئول فنی) باز است. `pytest tests/reporting -q` → **۲۴ passed**؛ همان مجموعه با `--ds=config.settings_offline` → **۲۴ passed**؛ `ruff` پاس؛ `manage.py check` بدون مشکل؛ مهاجرت `reporting.0001_initial` اعمال شد.

## Phase 1 — Setup

- [x] T001 ایجاد اپ `backend/apps/reporting/` و افزودن به `INSTALLED_APPS`
- [x] T002 [P] ایجاد `backend/tests/reporting/__init__.py` و fixture نتیجهٔ تأییدشدهٔ ساختگی
- [x] T003 [P] ساخت قالب عناصر ۲۷گانه از سند در `backend/apps/reporting/templates_config.py` (ترتیب از داده، نه کد چاپ‌شده)

## Phase 2 — Foundational

- [x] T004 مدل `ResultSet`, `ResultVersion`, `ReportVersion`, `ExportTemplate`, `AnonymizationRule` در `backend/apps/reporting/models.py`
- [x] T005 گارد تغییرناپذیری نسخهٔ تأییدشده/گزارش منتشرشده در `save()` مدل‌ها
- [x] T006 مهاجرت `makemigrations reporting` و بازبینی
- [x] T007 سرویس `create_result_version(result, changes, reason, actor)` با دلیل اجباری در `backend/apps/reporting/services/review.py`

## Phase 3 — US1: بازبینی و تأیید (P1)

- [x] T008 [P] [US1] تست A19 در `backend/tests/reporting/test_result_versioning.py`
- [x] T009 [US1] API `POST /api/results/{id}/versions` با اعتبارسنجی دلیل غیرخالی (`backend/apps/reporting/api/views.py`)
- [x] T010 [US1] ثبت نسخهٔ قبلی به‌صورت قابل بازیابی و نمایش تاریخچه
- [x] T011 [US1] مسدودسازی نتیجهٔ تأییدنشده در مسیر گزارش (`backend/apps/reporting/services/exporter.py`)

## Phase 4 — US2: خروجی XLSX مشتری و داخلی (P1)

- [x] T012 [P] [US2] تست A14 در `backend/tests/reporting/test_xlsx_layout.py`
- [x] T013 [US2] سرویس `export_report(result_set, profile)` با `openpyxl` در `backend/apps/reporting/services/exporter.py`
- [x] T014 [US2] ذخیرهٔ فایل در مسیر خصوصی + هش SHA-256 در `backend/apps/reporting/services/storage.py`
- [x] T015 [US2] API `POST /api/reports` و `GET /api/reports/{id}/download` (فقط کاربر مجاز)
- [x] T016 [US2] حذف ستون‌های QC/ردپا/نام پرسنل از profile مشتری

## Phase 5 — US3: نسخه‌بندی گزارش (P2)

- [x] T017 [P] [US3] تست A31 در `backend/tests/reporting/test_report_immutability.py`
- [x] T018 [US3] شماره‌گذاری نسخهٔ گزارش و ارجاع به `ResultVersion` و `MethodVersion`

## Phase 6 — US4: بی‌نام‌سازی (P2)

- [x] T019 [P] [US4] تست A25 در `backend/tests/reporting/test_anonymization.py`
- [x] T020 [US4] سرویس `anonymize(notes, profile)` در `backend/apps/reporting/services/anonymize.py`

## Phase 7 — Polish

- [x] T021 [P] تست مقدار ناموجود: سلول خالی، نه صفر (`backend/tests/reporting/test_missing_value_blank.py`)
- [x] T022 اجرای `pytest tests/reporting -q --ds=config.settings_offline` و ثبت نتیجه
- [x] T023 به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` برای A14/A19/A25/A31
- [ ] T024 تأیید قالب گزارش توسط مسئول فنی (پیش‌نیاز تحویل، خارج از کد)

## Dependencies

`T001–T007` → `T008–T011` → `T012–T016` → `T017–T018` → `T019–T020` → `T021–T024`

## Parallel Examples

- T008، T012، T017، T019، T021 فایل‌های تست مستقل → موازی.
- T013 به T003 و T014 وابسته است.

## MVP

US1 + US2 (T001–T016): بازبینی با دلیل و دو خروجی XLSX، که A14/A19 را پوشش می‌دهد.
