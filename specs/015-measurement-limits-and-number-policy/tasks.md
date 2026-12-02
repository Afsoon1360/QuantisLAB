# Tasks: حدود اندازه‌گیری و سیاست اعداد

**Feature**: `specs/015-measurement-limits-and-number-policy` | **Tests**: درخواست‌شده | **A-cases**: A10, A14, A23

## Phase 1 — Setup

- [ ] T001 [P] ایجاد `backend/tests/rules/test_limits_validation.py`
- [ ] T002 [P] ایجاد `backend/tests/reporting/test_number_formatting.py`
- [ ] T003 افزودن مسیرهای `.../limits`, `.../number-policy`, `.../qualifier-policy` به `apps/rules/api/urls.py`

## Phase 2 — Foundational

- [ ] T004 مدل `MeasurementLimit` با یکتایی `(version, element, limit_kind)` و واحد اجباری
- [ ] T005 مدل `NumberPolicy` (ارقام معنادار، متن عدم قطعیت اختیاری)
- [ ] T006 مدل `QualifierPolicy` (سیاست `<`/`>`، رفتار منفی/صفر) با پیش‌فرض «تعریف‌نشده»
- [ ] T007 مهاجرت `rules` و بازبینی قیدها
- [ ] T008 [P] تست: حد بدون واحد، واحد ناسازگار، یا حد پایین بالاتر از بالا → رد

## Phase 3 — US1: چهار حد جدا (P1)

- [ ] T009 [US1] API ثبت/خواندن حد با مجوز `technical_manager` و ثبت رویداد
- [ ] T010 [US1] پرچم «معنای تأییدنشده» برای حدهای برآمده از قالب قدیمی
- [ ] T011 [P] [US1] تست: نتیجهٔ زیر حد پایین گزارش → مقدار خام حفظ و برچسب `<حد` طبق سیاست
- [ ] T012 [US1] اتصال `limit_status` موتور به سیاست نمایش در `apps/reporting/services/formatting.py`

## Phase 4 — US2: سیاست `<`/`>`/منفی (P1)

- [ ] T013 [US2] `test_qualifier_policy.py`: چهار مقدار منفی/صفر/کمتر/بیشتر و خروجی هر یک
- [ ] T014 [US2] مسدودسازی `>` وقتی سیاست مجاز نمی‌داند؛ ثبت «نیازمند رقیق‌سازی»
- [ ] T015 [P] [US2] تست: منفی هرگز به صفر تبدیل نمی‌شود

## Phase 5 — US3: ارقام و عدم قطعیت (P2)

- [ ] T016 [US3] API ثبت سیاست اعداد و اعتبارسنجی بازهٔ ۱–۶ رقم
- [ ] T017 [US3] گرد‌کردن فقط در خروجی با `quantize` و بدون تغییر مقدار ذخیره‌شده
- [ ] T018 [P] [US3] تست: `96.0000` با ۳ رقم → `96.0` در فایل و بدون تغییر در دیتابیس
- [ ] T019 [P] [US3] تست: عدم قطعیت خالی حذف می‌شود، نه صفر

## Phase 6 — Polish

- [ ] T020 snapshot حد در گزارش و تست ثابت‌ماندن گزارش قبلی پس از تغییر حد
- [ ] T021 اجرای `pytest tests/rules tests/reporting -q` و ثبت نتیجه
- [ ] T022 ثبت Q12–Q14 در `docs/SCIENTIFIC_DECISIONS_PENDING_FA.md` و به‌روزرسانی `WORK_LOG.md`

## Dependencies

`T001–T008` → `T009–T012` → `T013–T015` → `T016–T019` → `T020–T022`

**وابستگی بیرونی:** ۰۰۴ (نسخه‌دارسازی)، ۰۰۵ (وضعیت حد در موتور)، ۰۰۶ (خروجی).

## Parallel Examples

- T001، T002، T008، T011، T015، T018، T019 مستقل → موازی.

## MVP

US1 + US2: حد و سیاست نمایش، که A10/A23 را در خروجی کامل می‌کند.
