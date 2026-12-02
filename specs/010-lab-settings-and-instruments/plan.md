# Implementation Plan: تنظیمات پایه آزمایشگاه

**Branch**: `010-lab-settings-and-instruments` | **Spec**: `specs/010-lab-settings-and-instruments/spec.md`
**Acceptance**: پیش‌نیاز A18/A21؛ آزمون مستقیم A جدید ندارد

## Summary

دستگاه، نوع آزمون، عنصر/واحد/ماتریس و نوبت دستگاه را به‌عنوان تنظیمات پایه و بدون مقدار علمی پیش‌فرض اضافه می‌کند و فایل آپلودشده را به نوبت دستگاه وصل می‌کند.

## Technical Context

- Django 5.2 + DRF؛ اپ جدید `backend/apps/labconfig/`
- PostgreSQL 17 با قید یکتایی و `PROTECT` روی رکوردهای دارای سابقه
- مجوز از `apps.accounts.permissions` و ماتریس ۰۰۹؛ بدون تعریف نقش جدید
- بدون کتابخانهٔ جدید

## Constitution Check

| اصل | وضعیت | توضیح |
|---|---|---|
| ۳ (داده خام تغییرناپذیر) | PASS | حذف فیزیکی دستگاه/عنصر ممنوع؛ فقط غیرفعال |
| ۴ (بدون حد پیش‌فرض) | PASS | هیچ مقدار علمی در این پلن ذخیره نمی‌شود |
| ۵ (فقط نسخهٔ مصوب) | PASS | نوبت بدون روش مصوب ارزیابی نمی‌شود |
| ۷ (نسخه‌دار و تغییرناپذیر) | PASS | گزارش به شناسه دستگاه/روش ارجاع می‌دهد، نه نام قابل تغییر |
| ۱۰ (دسترسی پیش‌فرض بسته) | PASS | تنظیمات فقط با مجوز صریح |

## Phase 0 — تصمیم‌های طراحی

1. **کلید دستگاه** ← یکتایی `(name, model)`؛ نام تنها کافی نیست.
2. **واردکنندهٔ آزموده** ← فیلد `has_tested_importer` جدا از `is_active`.
3. **نوبت دستگاه** ← `InstrumentRun` با `instrument`, `test_type`, `method_version?`, `started_at`, `status`.
4. **اتصال فایل به نوبت** ← `UploadedFile.run` اجباری برای فایل‌های جدید؛ رکوردهای قدیمی با `run=None` و پرچم «بدون نوبت» می‌مانند.
5. **عناصر روش** ← `MethodElement(method_version, element, unit, display_order)` با یکتایی `(method_version, element)`.
6. **حذف** ← `on_delete=PROTECT` و مسیر «غیرفعال‌سازی» به‌جای حذف.

## Phase 1 — طراحی

- **مدل‌ها** (`backend/apps/labconfig/models.py`): `Instrument`, `TestType`, `Element`, `Unit`, `Matrix`, `InstrumentRun`, `MethodElement`
- **سرویس‌ها** (`services.py`): `create_run`, `deactivate`, `assign_method`, `assert_single_active_method`
- **API**: `GET/POST /api/lab/instruments`, `/api/lab/test-types`, `/api/lab/elements`, `/api/lab/runs`, `GET /api/lab/runs/{id}/files`
- **تست‌ها** (`backend/tests/labconfig/`): یکتایی کلید، غیرفعال‌سازی بدون حذف، نوبت بدون روش مصوب، اتصال فایل به نوبت

## Project Structure

```text
backend/apps/labconfig/
├── models.py
├── services.py
├── permissions.py
├── api/{views.py,serializers.py,urls.py}
└── migrations/
backend/tests/labconfig/
```

## Risks

| ریسک | کاهش |
|---|---|
| اجباری‌شدن نوبت، آپلودهای موجود را بشکند | مهاجرت با `run=None` و پرچم، سپس اجباری‌کردن برای فایل جدید |
| حذف تنظیمات باعث از دست رفتن سابقه شود | `PROTECT` + مسیر غیرفعال‌سازی + تست |
| تعریف دستگاه به‌عنوان «آماده» تفسیر شود | فیلد جدا + متن UI صریح |

## Done When

- نوبت دستگاه و اتصال فایل با تست واقعی پاس شود
- هیچ تنظیمات پایه‌ای حذف فیزیکی نشود
- مجوز نوشتن تنظیمات فقط برای نقش‌های مجاز باشد
