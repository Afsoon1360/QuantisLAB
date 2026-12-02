# Implementation Plan: چرخهٔ رقیق‌سازی و آزمون تکراری

**Branch**: `016-dilution-and-retest-cycle` | **Spec**: `specs/016-dilution-and-retest-cycle/spec.md`
**Acceptance**: A10 (کامل)، بخشی از A19

## Summary

ثبت رقیق‌سازی، قرائت مجدد، انتخاب قرائت معتبر و بستن چرخه را با حفظ کامل قرائت اولیه و ردپای انتخاب می‌سازد.

## Technical Context

- اپ جدید `backend/apps/retest/` یا توسعهٔ `apps/imports/` برای پیوند قرائت‌ها (تصمیم در Phase 0)
- PostgreSQL با `PROTECT` و قیدهای اعتبار عامل
- مجوز از `apps.accounts.permissions` (نقش کارشناس/مسئول فنی)
- بدون کتابخانهٔ جدید

## Constitution Check

| اصل | وضعیت | توضیح |
|---|---|---|
| ۳ (داده خام تغییرناپذیر) | PASS | قرائت اولیه حفظ می‌شود |
| ۶ (بدون جایگزینی خاموش) | PASS | انتخاب با دلیل و کاربر ثبت می‌شود |
| ۷ (نسخه و دلیل) | PASS | انتخاب قرائت و بازپردازش نسخه‌دار |
| ۴ (بدون حدس) | PASS | عامل نامعتبر رد می‌شود |

## Phase 0 — تصمیم‌های طراحی

1. **جای اپ** ← مدل‌ها در `apps/imports/` (چون به `RunReading` وصل‌اند) با فایل جدا `models_retest.py` یا اپ `apps/retest/`؛ انتخاب: اپ `apps/retest/` با `ForeignKey` به reading.
2. **عامل رقیق‌سازی** ← `Decimal` بزرگ‌تر از صفر، واحد بدون بعد؛ اعتبارسنجی در مدل و سرویس.
3. **انتخاب قرائت** ← `ReadingSelection(reading, selected, superseded_by, reason, actor)` با یکتایی «یک انتخاب فعال برای هر نمونه/عنصر».
4. **بستن چرخه** ← `RetestCycle.status` با رویداد و دلیل.
5. **گزارش** ← ۰۰۶ ارجاع به قرائت انتخاب‌شده و رقیق‌سازی را از این مدل‌ها می‌خواند.

## Phase 1 — طراحی

- **مدل‌ها**: `DilutionEvent`, `RetestRequest`, `RetestReading`, `ReadingSelection`, `RetestCycle`
- **سرویس‌ها**: `record_dilution`, `request_retest`, `select_reading`, `close_cycle`
- **API**: `POST /api/retest/dilutions`, `POST /api/retest/requests`, `POST /api/retest/readings`, `POST /api/retest/select`, `POST /api/retest/cycles/{id}/close`
- **تست‌ها**: `backend/tests/retest/test_dilution_validation.py`, `test_reading_selection.py`, `test_no_silent_replace.py`

## Project Structure

```text
backend/apps/retest/{models.py,services.py,permissions.py,api/}
backend/tests/retest/
frontend/src/pages/review/RetestCyclePanel.tsx
```

## Risks

| ریسک | کاهش |
|---|---|
| حذف ناخواستهٔ قرائت اولیه | `PROTECT` + تست منفی |
| انتخاب دو قرائت هم‌زمان | قید یکتایی انتخاب فعال + تراکنش |
| گم‌شدن پیوند در گزارش | ارجاع اجباری در ۰۰۶ + تست |

## Done When

- رقیق‌سازی با عامل و علت ثبت و قرائت اولیه حفظ شود
- انتخاب قرائت فقط با دلیل و با ردپا ممکن باشد
- گزارش، قرائت و رقیق‌سازی مبدأ را نشان دهد
