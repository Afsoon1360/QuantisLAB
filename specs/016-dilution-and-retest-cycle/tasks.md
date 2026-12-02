# Tasks: چرخهٔ رقیق‌سازی و آزمون تکراری

**Feature**: `specs/016-dilution-and-retest-cycle` | **Tests**: درخواست‌شده | **A-cases**: A10، بخشی از A19

## Phase 1 — Setup

- [ ] T001 ایجاد اپ `backend/apps/retest/` و افزودن به `INSTALLED_APPS`
- [ ] T002 [P] ایجاد `backend/tests/retest/__init__.py` و fixture قرائت با مقدار بالای محدوده
- [ ] T003 افزودن مسیر `api/retest/` به `backend/config/urls.py`

## Phase 2 — Foundational

- [ ] T004 مدل `DilutionEvent` (قرائت مبنا، عامل Decimal، مقدار/واحد، علت، کاربر، زمان)
- [ ] T005 مدل `RetestRequest` و `RetestReading` با پیوند به نمونه/درخواست آزمون
- [ ] T006 مدل `ReadingSelection` با یکتایی انتخاب فعال و دلیل اجباری
- [ ] T007 مدل `RetestCycle` با وضعیت باز/بسته و رویداد بستن
- [ ] T008 مهاجرت `makemigrations retest` و بازبینی قیدها
- [ ] T009 [P] تست: عامل صفر/منفی/واحد ناسازگار → رد
- [ ] T010 [P] تست: حذف قرائت اولیه ممنوع (`PROTECT`)

## Phase 3 — US1: رقیق‌سازی (P1)

- [ ] T011 [US1] سرویس `record_dilution(...)` با `transaction.atomic` و بررسی مجوز
- [ ] T012 [US1] API `POST /api/retest/dilutions` با علت اجباری
- [ ] T013 [P] [US1] تست: نتیجهٔ بالای محدوده + ثبت رقیق‌سازی → قرائت اولیه دست‌نخورده و پیوند برقرار

## Phase 4 — US2: قرائت مجدد و انتخاب (P1)

- [ ] T014 [US2] سرویس `request_retest` و `select_reading` با دلیل و کاربر
- [ ] T015 [US2] API `POST /api/retest/requests`, `/readings`, `/select`
- [ ] T016 [P] [US2] تست: دو قرائت، انتخاب یکی، دیگری «جایگزین» و حفظ‌شده
- [ ] T017 [P] [US2] تست: انتخاب بدون دلیل → ۴۰۰

## Phase 5 — US3: ممنوعیت جایگزینی خاموش (P2)

- [ ] T018 [US3] بازبینی مسیرها: هیچ `delete`/`update` روی قرائت اولیه
- [ ] T019 [US3] بازپردازش با قواعد جدید → نسخهٔ نتیجهٔ تازه (اتصال به ۰۰۵/۰۰۶)
- [ ] T020 [P] [US3] تست: بازپردازش، نتیجهٔ قبلی را بازنویسی نمی‌کند

## Phase 6 — UI و Polish

- [ ] T021 `frontend/src/pages/review/RetestCyclePanel.tsx` با فرم رقیق‌سازی و انتخاب قرائت
- [ ] T022 اجرای `pytest tests/retest -q` و `npm run build` و ثبت نتیجه
- [ ] T023 به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` (A10 کامل) و `WORK_LOG.md`

## Dependencies

`T001–T010` → `T011–T013` → `T014–T017` → `T018–T020` → `T021–T023`

**وابستگی بیرونی:** ۰۰۵ (وضعیت خارج از محدوده)، ۰۰۶ (نسخهٔ نتیجه)، ۰۱۳ (درخواست از صفحهٔ کارشناس).

## Parallel Examples

- T002، T009، T010، T013، T016، T017، T020 مستقل → موازی.

## MVP

US1 + US2 (T001–T017): رقیق‌سازی و انتخاب قرائت، که A10 را کامل می‌کند.
