# Tasks: سخت‌سازی پیاده‌سازی برش نخست

**Feature**: `specs/000-foundation-hardening` | **Tests**: اجباری | **A-cases**: A01, A12, A25 (بخش فایل)
**آخرین اجرا**: `pytest tests -q --ds=config.settings_offline` → **43 passed**

## Phase 1 — Setup

- [x] T001 بررسی نوشتن‌پذیری `backend/config/settings.py` و `backend/config/urls.py` — نتیجه: هر دو `PermissionError` (ACL بسته)
- [x] T002 بررسی خوانایی `C:\QuantisLAB_Runtime\secrets\backend.env` — نتیجه: `PermissionError` (ناخوانا)

## Phase 2 — Foundational

- [x] T003 اصلاح `UniqueConstraint` مدل `MeasuredValue` به `(reading, source_sheet, source_cell)` در `backend/apps/imports/models.py`
- [x] T004 افزودن مدل `AuditEvent` (actor, action, source_file, file_sha256, details, created_at) در `backend/apps/imports/models.py`
- [x] T005 تولید مهاجرت `0002_auditevent_and_more.py` با `makemigrations imports --settings=config.settings_offline` و بازبینی متن آن
- [x] T006 افزودن helper `record_audit(...)` در `backend/apps/imports/services/audit.py`

## Phase 3 — US1: یکتایی provenance

- [x] T007 [P] [US1] تست `backend/tests/imports/test_measured_value_constraint.py` (سه تست: NULL، عنصر متفاوت، سلول متفاوت)
- [x] T008 [US1] بازبینی مهاجرت: `RemoveConstraint` قید قدیمی + `AddConstraint` روی سه ستون غیرNULL

## Phase 4 — US2: شمارش و صفحه‌بندی

- [x] T009 [US2] جایگزینی شمارش درون‌حافظه‌ای با `values(...).annotate(Count("id"))` در `backend/apps/imports/api/views.py`
- [x] T010 [US2] پیاده‌سازی `page`/`page_size` (پیش‌فرض ۱۰۰، سقف ۵۰۰) و حذف `prefetch_related` کل فایل
- [x] T011 [US2] افزودن بلوک `pagination` به پاسخ پیش‌نمایش
- [x] T012 [P] [US2] تست `backend/tests/imports/test_preview_pagination.py`: ۶۰۰ قرائت / ۱۲۰۰ مقدار → شمارش کامل و صفحهٔ ۱۰۰ ردیفی
- [x] T013 [P] [US2] تست صفحهٔ دوم، `page` خارج از بازه (404) و سقف `page_size` در همان فایل تست

## Phase 5 — US3: دسترسی ناشناس

- [x] T014 [P] [US3] تست `backend/tests/imports/test_endpoints_require_auth.py`: هر دو endpoint ناشناس → 401/403 و بدون رکورد

## Phase 6 — US4: حسابرسی

- [x] T015 [US4] ثبت `file_uploaded` در `ImportFileUploadView.post` (شامل حالت‌های `parse_failed` و `parse_limit_exceeded`)
- [x] T016 [US4] ثبت `file_viewed` در `ImportFilePreviewView.get` با `page`/`page_size` در `details`
- [x] T017 [P] [US4] تست `backend/tests/imports/test_audit_events.py` (چهار تست شامل تکرار ردشده و خطای پارس)
- [x] T018 [US4] `AuditEventAdmin` فقط‌خواندنی در `backend/apps/imports/admin.py` (بدون add/change/delete)

## Phase 7 — Polish

- [x] T019 به‌روزرسانی `specs/001-icp-oes-xlsx-import/contracts/imports-files-api.md` با `pagination` و قید جدید
- [x] T020 اجرای `pytest tests -q --ds=config.settings_offline` → **43 passed in 1.73s**؛ `ruff` → All checks passed؛ `manage.py check` → no issues
- [x] T021 اجرای `migrate` و `pytest` با `config.settings` واقعی روی PostgreSQL — **انجام شد (۱ دسامبر ۲۰۲۶)**: دسترسی به `backend.env` باز شد؛ `migrate` مهاجرت‌های `imports` را اعمال کرد و `pytest tests -q` روی دیتابیس تست `test_quantislab` → **60 passed** (با `--reuse-db`، چون نقش برنامه `CREATEDB` ندارد)

## Dependencies

`T001–T006` → `T007–T008` → `T009–T013` → `T014` → `T015–T018` → `T019–T020` → T021 (انجام شد)

## MVP

US1 + US2 + US3 (T001–T014): قید درست، شمارش کامل و دسترسی بسته.
