# Implementation Plan: واردکنندهٔ دستگاه دوم

**Branch**: `023-second-instrument-importer` | **Spec**: `specs/023-second-instrument-importer/spec.md`
**Acceptance**: A01، A02، A07 (نسخهٔ قالب دوم) — مسدود

## Summary

ساختار افزونهٔ پارسر برای قالب دوم و مسدودسازی دستگاه بدون واردکننده را آماده می‌کند؛ پیاده‌سازی واقعی پس از دریافت فایل بی‌نام دستگاه دوم.

## Technical Context

- اپ `backend/apps/imports/parser/` با `profiles/` برای هر قالب
- `ParserProfile` نسخه‌دار؛ انتخاب پروفایل از `InstrumentFormat`
- بدون کتابخانهٔ جدید (openpyxl موجود)

## Constitution Check

| اصل | وضعیت | توضیح |
|---|---|---|
| ۳ (provenance کامل) | PASS | همان قواعد پارسر اول |
| ۴ (بدون حدس) | PASS | بدون فایل واقعی، کدی نوشته نمی‌شود |
| ۶ (بدون تبدیل خاموش) | PASS | وضعیت معنایی حفظ می‌شود |
| ۹ (استک مصوب) | PASS | بدون وابستگی جدید |

## Phase 0 — تصمیم‌های طراحی

1. **مرز افزونه** ← `ParserProfile` با `detect(workbook)`, `parse(workbook)` و `version`.
2. **انتخاب** ← از `InstrumentFormat`؛ نبود پروفایل → ۴۰۹ با پیام «واردکننده ندارد».
3. **نسخه** ← `parser_version` در `UploadedFile` و در رکورد مقادیر.
4. **مسدودسازی** ← آپلود برای دستگاه بدون پروفایل آزموده رد می‌شود.
5. **پیاده‌سازی دوم** ← فقط پس از دریافت فایل واقعی بی‌نام و تأیید ساختار.

## Phase 1 — طراحی

- **بک‌اند**: `apps/imports/parser/profiles/{base.py,icp_oes.py}` (بازآرایی بدون تغییر رفتار)، `api/upload.py` (بررسی پروفایل)
- **تست‌ها**: `backend/tests/parser/test_profile_dispatch.py`, `test_no_profile_blocks_upload.py`

## Project Structure

```text
backend/apps/imports/parser/profiles/{base.py,icp_oes.py}
backend/tests/parser/test_profile_dispatch.py
```

## Risks

| ریسک | کاهش |
|---|---|
| بازآرایی، پارسر فعلی را بشکند | تست‌های ۰۰۱ باید بدون تغییر پاس شوند |
| ساخت حدسی قالب دوم | مسدودسازی صریح تا دریافت فایل واقعی |
| اختلاط نسخه‌ها | `parser_version` در هر رکورد |

## Done When

- دستگاه بدون واردکننده آپلود را رد کند
- پارسر اول پس از بازآرایی بدون تغییر رفتار پاس شود
- (پس از دریافت فایل) پروفایل دوم با provenance کامل آزموده شود
