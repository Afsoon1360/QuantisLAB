# Tasks: پذیرش نمونه و شماره‌گذاری شمسی

**Feature**: `specs/007-sample-reception-numbering` | **Tests**: درخواست‌شده | **A-cases**: A15, A16, A17, A18, A21
**وضعیت اجرا (۲ دسامبر ۲۰۲۶)**: ۲۳/۲۳ تسک انجام شد. `pytest tests/samples -q` → **۲۰ passed** روی PostgreSQL (شامل ۵۰ درخواست هم‌زمان)؛ همان مجموعه offline → **۱۹ passed، ۱ skipped** (قفل سطری `select_for_update` در SQLite وجود ندارد)؛ `ruff` پاس؛ `manage.py check` بدون مشکل؛ مهاجرت `samples.0001_initial` اعمال شد. کتابخانهٔ `jdatetime` از قبل در `requirements.in` ثبت بود (نسخهٔ نصب‌شده ۵.۳.۰) و هیچ تبدیل تاریخ دستی نوشته نشد.

## Phase 1 — Setup

- [x] T001 بررسی و انتخاب کتابخانهٔ تبدیل تاریخ شمسی و ثبت نسخه در `backend/requirements.in`
- [x] T002 ایجاد اپ `backend/apps/samples/` و افزودن به `INSTALLED_APPS`
- [x] T003 [P] ایجاد `backend/tests/samples/__init__.py`

## Phase 2 — Foundational

- [x] T004 مدل `Project`, `Case`, `Sample` در `backend/apps/samples/models.py`
- [x] T005 مدل `ReceptionCounter(year, month, last_value)` با `UniqueConstraint(year, month)` در `backend/apps/samples/models.py`
- [x] T006 مهاجرت `makemigrations samples` و بازبینی قیدها
- [x] T007 سرویس `jalali_month(date)` با استفاده از کتابخانه (بدون محاسبهٔ دستی) در `backend/apps/samples/services/calendar.py`
- [x] T008 استفاده از نقش‌های ویژگی ۰۰۹ (`backend/apps/accounts/roles.py`) در permission classes نمونه‌ها؛ بدون تعریف مجدد نقش

## Phase 3 — US1: شمارهٔ ماهانه بدون تکرار (P1)

- [x] T009 [P] [US1] تست A15 در `backend/tests/samples/test_concurrent_sequence.py` (۵۰ درخواست موازی)
- [x] T010 [US1] سرویس `accept_sample(payload)` با `transaction.atomic` و `select_for_update` در `backend/apps/samples/services/reception.py`
- [x] T011 [US1] آزمون مرزی A16 در `backend/tests/samples/test_jalali_rollover.py`
- [x] T012 [US1] API `POST /api/samples` و `GET /api/samples` در `backend/apps/samples/api/`
- [x] T013 [US1] گارد تغییرناپذیری شمارهٔ پذیرش پس از صدور

## Phase 4 — US2: منشأ داخلی/خارجی (P2)

- [x] T014 [P] [US2] تست A17 در `backend/tests/samples/test_origin_separation.py`
- [x] T015 [US2] فیلدهای منشأ و مشخصات آورنده با دسترسی محدود (`backend/apps/samples/models.py`)
- [x] T016 [US2] تفکیک در فهرست/گزارش (`backend/apps/samples/api/serializers.py`)

## Phase 5 — US3: اتصال به پروندهٔ پروژه (P2)

- [x] T017 [P] [US3] تست A18 در `backend/tests/samples/test_multi_project.py`
- [x] T018 [US3] اجبار `Sample.project` و گزارش تعارض نگاشت شناسه

## Phase 6 — US4: نقش‌ها و هم‌زمانی (P3)

- [x] T019 [P] [US4] تست A21 در `backend/tests/samples/test_roles.py`
- [x] T020 [US4] permission classes و ثبت رویداد تلاش غیرمجاز

## Phase 7 — Polish

- [x] T021 اجرای `pytest tests/samples -q --ds=config.settings_offline` و ثبت نتیجه
- [x] T022 [P] تست سناریوی خطای شبکه پس از افزایش شمارنده (بدون شمارهٔ تکراری)
- [x] T023 ثبت شواهد A15–A18/A21 در `docs/ACCEPTANCE_TRACEABILITY_FA.md`

## Dependencies

`T001–T008` → `T009–T013` → `T014–T016` → `T017–T018` → `T019–T020` → `T021–T023`

## Parallel Examples

- T009، T011، T014، T017، T019 فایل‌های تست مستقل → موازی پس از T010.

## MVP

US1 تنها (T001–T013): شمارهٔ پذیرش اتمیک شمسی که A15/A16 را پاس می‌کند.
