# Tasks: حدود اندازه‌گیری و سیاست اعداد

**Feature**: `specs/015-measurement-limits-and-number-policy` | **Tests**: درخواست‌شده | **A-cases**: A10, A14, A23

**نتیجه:** ۲۲/۲۲ انجام شد (۶ دسامبر ۲۰۲۶). کل تست‌ها: `pytest tests -q` → **387 passed**.

## Phase 1 — Setup

- [x] T001 [P] ایجاد `backend/tests/rules/test_limits_validation.py` — ۱۲ تست (واحد اجباری، واحد ناسازگار، ترتیب حدها، MDL>LOQ، مقدار منفی، یکتایی، برچسب خنثی، قفل نسخهٔ مصوب، API نقش، رقم >۶، ۴۰۹)
- [x] T002 [P] ایجاد `backend/tests/reporting/test_number_formatting.py` — ۷ تست (گرد‌کردن کپی، ثبات مقدار ذخیره‌شده، سلول گرد‌شده، بدون سیاست، عدم قطعیت خالی، عدم قطعیت موجود، وضعیت حد)
- [x] T003 افزودن مسیرهای `.../limits`, `.../number-policy`, `.../qualifier-policy` به `apps/rules/api/urls.py` — پیش از مسیر عمومی `<str:action>` تا «limits» به‌عنوان اکشن خوانده نشود

## Phase 2 — Foundational

- [x] T004 مدل `MeasurementLimit` با یکتایی `(version, element, limit_kind)` و واحد اجباری — `apps/rules/models.py` + قید `limit_value_non_negative`
- [x] T005 مدل `NumberPolicy` (ارقام معنادار ۱–۶، `rounding_mode`، متن عدم قطعیت اختیاری)
- [x] T006 مدل `QualifierPolicy` (سیاست `<`/`>`/منفی/صفر) با پیش‌فرض «تعریف‌نشده» برای هر چهار ستون؛ `is_defined` فقط وقتی هر چهار ستون تعریف شده باشند True است
- [x] T007 مهاجرت `rules/0003_…` و `reporting/0002_reportversion_limits_snapshot.py` تولید و بازبینی شد
- [x] T008 [P] تست: حد بدون واحد، واحد ناسازگار، حد پایین بالاتر از بالا → رد — `tests/rules/test_limits_validation.py`

## Phase 3 — US1: چهار حد جدا (P1)

- [x] T009 [US1] API ثبت/خواندن حد با مجوز `technical_manager` و ثبت رویداد — `apps/rules/api/limits.py`، سرویس `apps/rules/limits.py`، رویداد `limit_changed`
- [x] T010 [US1] پرچم «معنای تأییدنشده» برای حدهای برآمده از قالب قدیمی — `meaning_confirmed` + `limit_label()` با برچسب خنثی «حد گزارش فعلی»
- [x] T011 [P] [US1] تست: نتیجهٔ زیر حد پایین گزارش → مقدار خام حفظ و برچسب `<حد` طبق سیاست — `test_qualifier_policy.py`
- [x] T012 [US1] اتصال `limit_status` موتور به سیاست نمایش در `apps/reporting/services/formatting.py` — `limit_status()` در `apps/rules/limits.py`؛ خروجی Excel از `format_result()` استفاده می‌کند

## Phase 4 — US2: سیاست `<`/`>`/منفی (P1)

- [x] T013 [US2] `test_qualifier_policy.py`: چهار مقدار منفی/صفر/کمتر/بیشتر و خروجی هر یک — ۱۱ تست
- [x] T014 [US2] مسدودسازی `>` وقتی سیاست مجاز نمی‌داند؛ ثبت «نیازمند رقیق‌سازی» — `needs_dilution` و ستون QC شیت داخلی
- [x] T015 [P] [US2] تست: منفی هرگز به صفر تبدیل نمی‌شود — `test_a_negative_value_is_never_turned_into_zero`

## Phase 5 — US3: ارقام و عدم قطعیت (P2)

- [x] T016 [US3] API ثبت سیاست اعداد و اعتبارسنجی بازهٔ ۱–۶ رقم — `MethodNumberPolicyView` + سریالایزر
- [x] T017 [US3] گرد‌کردن فقط در خروجی با `quantize` و بدون تغییر مقدار ذخیره‌شده — `round_significant` در `formatting.py`
- [x] T018 [P] [US3] تست: `96.0000` با ۳ رقم → `96.0` در فایل و بدون تغییر در دیتابیس
- [x] T019 [P] [US3] تست: عدم قطعیت خالی حذف می‌شود، نه صفر — ستون «Uncertainty» شیت داخلی

## Phase 6 — Polish

- [x] T020 snapshot حد در گزارش و تست ثابت‌ماندن گزارش قبلی پس از تغییر حد — `ReportVersion.limits_snapshot`، `_limit_gate()`، `test_limit_snapshot_in_report.py` (۳ تست)
- [x] T021 اجرای `pytest tests/rules tests/reporting -q` و ثبت نتیجه — **146 passed**؛ کل مجموعه **387 passed**
- [x] T022 ثبت Q12–Q14 در `docs/SCIENTIFIC_DECISIONS_PENDING_FA.md` و به‌روزرسانی `WORK_LOG.md` — بخش ۲۷

## Dependencies

`T001–T008` → `T009–T012` → `T013–T015` → `T016–T019` → `T020–T022`

**وابستگی بیرونی:** ۰۰۴ (نسخه‌دارسازی)، ۰۰۵ (وضعیت حد در موتور)، ۰۰۶ (خروجی).

## Parallel Examples

- T001، T002، T008، T011، T015، T018، T019 مستقل → موازی.

## MVP

US1 + US2: حد و سیاست نمایش، که A10/A23 را در خروجی کامل می‌کند.

## انحراف‌های اجرا

1. **سرویس در `apps/rules/limits.py`، نه `apps/rules/services/limits.py`** — پکیج `services.py` اکنون یک ماژول است و ساخت پوشهٔ هم‌نام، importهای موجود را می‌شکند؛ منطق تازه در ماژول جدا نگه داشته شد.
2. **دروازهٔ انتشار در `issue_report()` است، نه در `build_workbook()`** — `build_workbook` برای پیش‌نمایش هم استفاده می‌شود؛ قاعدهٔ FR-008 فقط صدور رسمی را مسدود می‌کند.
3. **سیاست `QualifierPolicy` با `OneToOneField`** — هر نسخهٔ روش یک سیاست دارد، نه یک سیاست برای هر عنصر؛ ارقام وعدم قطعیت عنصر‌محور ماندند (`NumberPolicy`).
4. **`NumberPolicy` و `QualifierPolicy` روی نسخهٔ مصوب تغییر نمی‌کنند** (همان قفل `MeasurementLimit`)؛ تغییر یعنی نسخهٔ پیش‌نویس جدید. پس از تأیید نسخهٔ تازه، گزارش قبلی با snapshot خودش ثابت می‌ماند.
5. **ستون‌های شیت داخلی دو تا شد** — «Limit status» و «Uncertainty» به انتهای `INTERNAL_EXTRA_COLUMNS` اضافه شدند؛ شیت مشتری بی‌تغییر است.
6. **fixture گزارش** اکنون روش را پیش‌نویس می‌سازد، حد `low_report` را ثبت می‌کند و بعد مصوب می‌کند — چون سرویس، ثبت حد روی نسخهٔ مصوب را رد می‌کند.
7. **مقدار منفی با سیاست «زیر حد»** برچسب `<حد` و پرچم `negative` می‌گیرد (سناریوی ۱ سند)؛ مقدار عددی هرگز صفر نمی‌شود.
