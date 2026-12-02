# Implementation Plan: حدود اندازه‌گیری و سیاست اعداد

**Branch**: `015-measurement-limits-and-number-policy` | **Spec**: `specs/015-measurement-limits-and-number-policy/spec.md`
**Acceptance**: A10، A14، A23 (بخش گزارش)، Q12–Q14

## Summary

چهار مفهوم حد، سیاست نمایش `<`/`>`/منفی و قاعدهٔ ارقام معنادار/عدم قطعیت را در سطح روش/عنصر اضافه می‌کند و محاسبه و گرد‌کردن را از هم جدا نگه می‌دارد.

## Technical Context

- اپ موجود `backend/apps/rules/` (نسخه‌دار) برای نگه‌داری حد و سیاست اعداد
- اپ موجود `backend/apps/reporting/` (۰۰۶) برای مصرف در خروجی
- Decimal در محاسبه؛ گرد‌کردن فقط در serializer/خروجی
- بدون کتابخانهٔ جدید

## Constitution Check

| اصل | وضعیت | توضیح |
|---|---|---|
| ۴ (BLOCK/REVIEW در نبود تعریف) | PASS | حد تعریف‌نشده = مسدودسازی انتشار |
| ۶ (بدون تبدیل خاموش) | PASS | منفی/`<`/`>` حفظ می‌شوند |
| ۷ (نسخه‌دار و تغییرناپذیر) | PASS | حد نسخه‌دار؛ گزارش قبلی ثابت |
| ۸ (آزمون صریح) | PASS | A10/A14/A23 با تست |

## Phase 0 — تصمیم‌های طراحی

1. **مدل حد** ← `MeasurementLimit(version, element, limit_kind, value, unit)` با یکتایی `(version, element, limit_kind)`.
2. **نام‌گذاری** ← `limit_kind` شامل `mdl`, `loq`, `low_report`, `high_linear`; برچسب نمایش از نگاشت، نه متن خام فایل.
3. **سیاست نمایش** ← `QualifierPolicy(version, under_limit_style, over_limit_style, negative_behavior)` با پیش‌فرض «تعریف‌نشده».
4. **ارقام** ← `NumberPolicy(version, element, significant_digits, uncertainty_text?)`.
5. **گرد‌کردن** ← فقط `quantize` در لایهٔ خروجی؛ مقدار ذخیره‌شده بدون تغییر.
6. **سازگاری با ۰۰۵** ← موتور فقط `limit_status` (`below`, `within`, `above`, `unknown`) تولید می‌کند؛ تبدیل به متن گزارش در ۰۰۶.

## Phase 1 — طراحی

- **بک‌اند**: `apps/rules/models.py` (+ سه مدل و مهاجرت)، `apps/rules/services/limits.py`، `apps/reporting/services/formatting.py`
- **API**: `GET/POST /api/rules/methods/{id}/limits`, `.../number-policy`, `.../qualifier-policy` با مجوز `technical_manager`
- **تست‌ها**: `backend/tests/rules/test_limits_validation.py`, `test_limit_snapshot_in_report.py`, `backend/tests/reporting/test_number_formatting.py`, `test_qualifier_policy.py`

## Project Structure

```text
backend/apps/rules/models.py            (MeasurementLimit, NumberPolicy, QualifierPolicy)
backend/apps/rules/services/limits.py
backend/apps/rules/api/limits.py
backend/apps/reporting/services/formatting.py
backend/tests/rules/test_limits_validation.py
backend/tests/reporting/test_number_formatting.py
```

## Risks

| ریسک | کاهش |
|---|---|
| نام «MDL» بدون تأیید معنا | برچسب خنثی + پرچم تأییدنشده |
| گرد‌کردن، مقدار ذخیره‌شده را عوض کند | گرد‌کردن فقط در خروجی + تست برابری مقدار ذخیره‌شده |
| حد جدید گزارش قبلی را عوض کند | snapshot حد در گزارش + تست |

## Done When

- چهار حد جدا و معتبرسنجی‌شده ذخیره شوند
- هیچ تبدیل خاموش منفی/`<`/`>` باقی نماند
- گزارش قبلی پس از تغییر حد ثابت بماند
