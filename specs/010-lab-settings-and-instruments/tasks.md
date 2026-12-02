# Tasks: تنظیمات پایه آزمایشگاه

**Feature**: `specs/010-lab-settings-and-instruments` | **Tests**: درخواست‌شده | **A-cases**: پیش‌نیاز A18/A21
**وضعیت اجرا (۲ دسامبر ۲۰۲۶)**: ۲۲/۲۲ تسک انجام شد. `pytest tests/labconfig -q` → **۲۳ passed** روی PostgreSQL و همان روی SQLite (`--ds=config.settings_offline`)؛ `pytest tests -q` → **۲۹۷ passed**؛ `ruff` پاس؛ `manage.py check` بدون مشکل. مهاجرت‌های `labconfig.0001_initial` و `imports.0006_uploadedfile_run` اعمال شدند. هیچ حد/ضریب/طول‌موجی پیش‌فرض ساخته نمی‌شود؛ «واردکنندهٔ آزموده» بدون شاهد آزمون علامت نمی‌خورد.

## Phase 1 — Setup

- [x] T001 ایجاد اپ `backend/apps/labconfig/` و افزودن به `INSTALLED_APPS` در هر دو تنظیمات
- [x] T002 [P] ایجاد `backend/tests/labconfig/__init__.py` و fixture دستگاه/نوع آزمون ساختگی
- [x] T003 [P] افزودن مسیر `api/lab/` به `backend/config/urls.py`

## Phase 2 — Foundational

- [x] T004 مدل `Instrument` با یکتایی `(name, model)` و فیلد `has_tested_importer`
- [x] T005 مدل `TestType`, `Element`, `Unit`, `Matrix` با وضعیت فعال/غیرفعال
- [x] T006 مدل `InstrumentRun` (دستگاه، نوع آزمون، روش، زمان، وضعیت)
- [x] T007 مدل `MethodElement` با یکتایی `(method_version, element)` و ترتیب نمایش
- [x] T008 اتصال `UploadedFile.run` با `PROTECT` و مهاجرت دادهٔ موجود به `run=None`
- [x] T009 مهاجرت `makemigrations labconfig` و بازبینی قیدها
- [x] T010 [P] تست حذف فیزیکی ممنوع و غیرفعال‌سازی بدون اثر بر سابقه

## Phase 3 — US1: دستگاه و نوع آزمون (P1)

- [x] T011 [P] [US1] تست: دستگاه جدید «واردکنندهٔ آزموده ندارد» و «آمادهٔ ورود فایل» علامت نمی‌خورد
- [x] T012 [US1] API `GET/POST /api/lab/instruments` و `/api/lab/test-types` با مجوز `admin`
- [x] T013 [US1] رد ساخت نوبت روی دستگاه غیرفعال با پیام فارسی

## Phase 4 — US2: نوبت دستگاه و اتصال فایل (P1)

- [x] T014 [P] [US2] تست: آپلود فایل روی نوبت و پیوند فایل/نوبت/روش
- [x] T015 [US2] سرویس `create_run(...)` و `assign_method(...)` با `transaction.atomic`
- [x] T016 [US2] API `GET/POST /api/lab/runs` و `GET /api/lab/runs/{id}/files`
- [x] T017 [US2] نمایش روش مصوب متصل به نوبت از API پلن ۰۰۴ (`resolve_active_method`)؛ اگر نیست، پیام «روش مصوب متصل نیست» بدون تکرار منطق توقف که در ۰۰۴ است

## Phase 5 — US3: عناصر و واحدها (P2)

- [x] T018 [P] [US3] تست: عنصر تکراری یا واحد ناسازگار در یک روش رد می‌شود
- [x] T019 [US3] API `GET/POST /api/lab/methods/{id}/elements` با مجوز `technical_manager`
- [x] T020 [US3] رویداد ثبت تغییر تنظیمات با کاربر/زمان و شمارش تغییرات

## Phase 6 — Polish

- [x] T021 اجرای `pytest tests/labconfig -q` و ثبت نتیجه
- [x] T022 به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` (پیش‌نیاز A18/A21) و `WORK_LOG.md`

## Dependencies

`T001–T010` → `T011–T013` → `T014–T017` → `T018–T020` → `T021–T022`

## Parallel Examples

- T002، T011، T014، T018 فایل تست مستقل → موازی.

## MVP

US1 + US2 (T001–T017): دستگاه، نوع آزمون و نوبت متصل به فایل؛ پیش‌نیاز زنجیرهٔ ردیابی.
