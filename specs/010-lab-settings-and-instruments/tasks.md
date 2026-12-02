# Tasks: تنظیمات پایه آزمایشگاه

**Feature**: `specs/010-lab-settings-and-instruments` | **Tests**: درخواست‌شده | **A-cases**: پیش‌نیاز A18/A21
**وضعیت**: برنامه‌ریزی‌شده

## Phase 1 — Setup

- [ ] T001 ایجاد اپ `backend/apps/labconfig/` و افزودن به `INSTALLED_APPS` در هر دو تنظیمات
- [ ] T002 [P] ایجاد `backend/tests/labconfig/__init__.py` و fixture دستگاه/نوع آزمون ساختگی
- [ ] T003 [P] افزودن مسیر `api/lab/` به `backend/config/urls.py`

## Phase 2 — Foundational

- [ ] T004 مدل `Instrument` با یکتایی `(name, model)` و فیلد `has_tested_importer`
- [ ] T005 مدل `TestType`, `Element`, `Unit`, `Matrix` با وضعیت فعال/غیرفعال
- [ ] T006 مدل `InstrumentRun` (دستگاه، نوع آزمون، روش، زمان، وضعیت)
- [ ] T007 مدل `MethodElement` با یکتایی `(method_version, element)` و ترتیب نمایش
- [ ] T008 اتصال `UploadedFile.run` با `PROTECT` و مهاجرت دادهٔ موجود به `run=None`
- [ ] T009 مهاجرت `makemigrations labconfig` و بازبینی قیدها
- [ ] T010 [P] تست حذف فیزیکی ممنوع و غیرفعال‌سازی بدون اثر بر سابقه

## Phase 3 — US1: دستگاه و نوع آزمون (P1)

- [ ] T011 [P] [US1] تست: دستگاه جدید «واردکنندهٔ آزموده ندارد» و «آمادهٔ ورود فایل» علامت نمی‌خورد
- [ ] T012 [US1] API `GET/POST /api/lab/instruments` و `/api/lab/test-types` با مجوز `admin`
- [ ] T013 [US1] رد ساخت نوبت روی دستگاه غیرفعال با پیام فارسی

## Phase 4 — US2: نوبت دستگاه و اتصال فایل (P1)

- [ ] T014 [P] [US2] تست: آپلود فایل روی نوبت و پیوند فایل/نوبت/روش
- [ ] T015 [US2] سرویس `create_run(...)` و `assign_method(...)` با `transaction.atomic`
- [ ] T016 [US2] API `GET/POST /api/lab/runs` و `GET /api/lab/runs/{id}/files`
- [ ] T017 [US2] نمایش روش مصوب متصل به نوبت از API پلن ۰۰۴ (`resolve_active_method`)؛ اگر نیست، پیام «روش مصوب متصل نیست» بدون تکرار منطق توقف که در ۰۰۴ است

## Phase 5 — US3: عناصر و واحدها (P2)

- [ ] T018 [P] [US3] تست: عنصر تکراری یا واحد ناسازگار در یک روش رد می‌شود
- [ ] T019 [US3] API `GET/POST /api/lab/methods/{id}/elements` با مجوز `technical_manager`
- [ ] T020 [US3] رویداد ثبت تغییر تنظیمات با کاربر/زمان و شمارش تغییرات

## Phase 6 — Polish

- [ ] T021 اجرای `pytest tests/labconfig -q` و ثبت نتیجه
- [ ] T022 به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` (پیش‌نیاز A18/A21) و `WORK_LOG.md`

## Dependencies

`T001–T010` → `T011–T013` → `T014–T017` → `T018–T020` → `T021–T022`

## Parallel Examples

- T002، T011، T014، T018 فایل تست مستقل → موازی.

## MVP

US1 + US2 (T001–T017): دستگاه، نوع آزمون و نوبت متصل به فایل؛ پیش‌نیاز زنجیرهٔ ردیابی.
