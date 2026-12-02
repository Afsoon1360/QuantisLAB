# Implementation Plan: دادهٔ golden و تحویل مستندات

**Branch**: `022-golden-dataset-and-handover` | **Spec**: `specs/022-golden-dataset-and-handover/spec.md`
**Acceptance**: A13، A25، معیار پایان فاز ۱

## Summary

بستهٔ دادهٔ بی‌نام، golden cases با امضای کارشناس و مستندات نصب/کاربری را به‌عنوان تحویل غیرکدی (با ابزار کمکی) آماده می‌کند.

## Technical Context

- ابزار کمکی: دستور مدیریتی `manage.py verify_dataset --path` برای بازرسی الگوهای هویتی و چک‌سام
- مستندات در `docs/` و `ops/`
- بدون وابستگی جدید (استفاده از `openpyxl` موجود)

## Constitution Check

| اصل | وضعیت | توضیح |
|---|---|---|
| ۳ (داده واقعی محافظت‌شده) | PASS | بسته بیرون مخزن و بی‌نام |
| ۸ (آزمون صریح + امضا) | PASS | golden با امضای کارشناس |
| ۱۰ (حریم خصوصی) | PASS | بازرسی الگوهای هویتی |
| ۱۲ (مستندسازی شواهد) | PASS | مسیر و نتیجه ثبت می‌شود |

## Phase 0 — تصمیم‌های طراحی

1. **بی‌نام‌سازی** ← روش دستی + بازرسی خودکار با الگوهای نام/تلفن/کد ملی/مسیر ویندوزی.
2. **بسته** ← پوشهٔ بیرون مخزن با `MANIFEST.md` (فایل، چک‌سام، تاریخ) — مسیر با مالک تعیین می‌شود.
3. **Golden** ← جدول `GoldenCase` در `docs/GOLDEN_CASES_FA.md` با مسیر گام‌به‌گام و امضا.
4. **مستندات** ← `ops/DEPLOY_WINDOWS.md` (تکمیل ۰۰۸) + `docs/USER_GUIDE_FA.md`.

## Phase 1 — طراحی

- **ابزار**: `backend/apps/audit/management/commands/verify_dataset.py`
- **مستندات**: `docs/GOLDEN_CASES_FA.md`, `docs/USER_GUIDE_FA.md`, تکمیل `ops/DEPLOY_WINDOWS.md`
- **تست**: `backend/tests/audit/test_verify_dataset.py` (تشخیص نام/تلفن/مسیر در نمونهٔ ساختگی)

## Project Structure

```text
backend/apps/audit/management/commands/verify_dataset.py
backend/tests/audit/test_verify_dataset.py
docs/GOLDEN_CASES_FA.md
docs/USER_GUIDE_FA.md
```

## Risks

| ریسک | کاهش |
|---|---|
| باقی‌ماندن نام در فایل | بازرسی خودکار + بازبینی چشمی دوم |
| golden بدون امضا استفاده شود | ستون امضا اجباری در جدول |
| مستندات کهنه شوند | ارجاع از `WORK_LOG.md` و بازبینی در هر انتشار |

## Done When

- بستهٔ بی‌نام با چک‌سام و بازرسی پاس شود
- ۲–۳ golden case با امضا و مسیر گام‌به‌گام ثبت شود
- راهنمای نصب و کاربری روی نصب تازه آزموده شود
