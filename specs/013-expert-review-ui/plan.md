# Implementation Plan: صفحهٔ کارشناس و بازبینی

**Branch**: `013-expert-review-ui` | **Spec**: `specs/013-expert-review-ui/spec.md`
**Acceptance**: A19 (تغییر با دلیل)، A28 (نمایش پیشنهادی)، A34 (مجوز تغییر); A10 کامل در پلن ۰۱۶

## Summary

جدول بازبینی نتایج، جزئیات محاسبه، تغییر با دلیل و تأیید گروهی را روی API موجود ۰۰۵/۰۰۶ می‌سازد. چرخهٔ رقیق‌سازی در پلن ۰۱۶ است و این پلن فقط پیوند می‌دهد.

## Technical Context

- فرانت: React 19 + Ant Design 6 (Table با ستون ثابت و اسکرول افقی، Drawer برای جزئیات، Modal برای دلیل)
- API مصرفی: `GET /api/runs/{id}/results`, `POST /api/results/{id}/versions`, `POST /api/results/{id}/review`
- API جدید: `GET /api/runs/{id}/results?filter=needs_review` و bulk endpoint محدود
- بدون کتابخانهٔ جدید

## Constitution Check

| اصل | وضعیت | توضیح |
|---|---|---|
| ۳ (خام تغییرناپذیر) | PASS | UI فقط مقدار نهایی/طول‌موج را تغییر می‌دهد |
| ۵ (فقط نسخهٔ مصوب) | PASS | منبع نمایش، trace و نسخهٔ سنجاق‌شده است |
| ۷ (تغییر با دلیل و نسخه) | PASS | دلیل اجباری در UI و سرور |
| ۸ (آزمون صریح) | PASS | A19/A28 با تست واقعی |

## Phase 0 — تصمیم‌های طراحی

1. **جدول** ← ستون‌های بند ۸.۱ با `scroll={{x: 'max-content'}}` و ستون شناسه ثابت.
2. **جزئیات** ← Drawer با دادهٔ trace ذخیره‌شده (نه محاسبهٔ دوباره در مرورگر).
3. **تغییر** ← فرم کوچک با فیلد مقدار/طول‌موج + دلیل اجباری؛ ارسال به `versions`.
4. **تأیید گروهی** ← انتخاب ردیف‌های مجاز؛ سرور هر ردیف را دوباره اعتبارسنجی می‌کند و ردیف هشداردار را رد می‌کند.
5. **رقیق‌سازی** ← فقط پیوند/دکمه به چرخهٔ پلن ۰۱۶؛ هیچ مدل یا مسیر موازی در این پلن ساخته نمی‌شود.

## Phase 1 — طراحی

- **فرانت**: `pages/review/RunReviewPage.tsx`, `ResultsTable.tsx`, `TraceDrawer.tsx`, `ChangeValueModal.tsx`, `BulkApproveBar.tsx`, `RetestRequestModal.tsx`, `api/results.ts`
- **بک‌اند**: فیلتر `needs_review`, endpoint bulk با اعتبارسنجی ردیف‌به‌ردیف
- **تست‌ها**: `backend/tests/review/test_bulk_approve_guard.py`, `test_reason_required.py`, `test_retest_request_link.py`

## Project Structure

```text
frontend/src/pages/review/{RunReviewPage.tsx,ResultsTable.tsx,TraceDrawer.tsx,ChangeValueModal.tsx,BulkApproveBar.tsx,RetestRequestModal.tsx}
frontend/src/api/results.ts
backend/apps/reporting/api/review.py
backend/tests/review/
```

## Risks

| ریسک | کاهش |
|---|---|
| تأیید گروهی، ردیف هشداردار را هم بگیرد | اعتبارسنجی سرور ردیف‌به‌ردیف + تست |
| دیدن عدد پیشنهادی به‌جای رسمی | نشانه‌گذاری صریح ستون و برچسب |
| کندی جدول با هزاران ردیف | صفحه‌بندی سرور و ستون‌های ضروری |

## Done When

- تغییر بدون دلیل در UI و API رد شود
- جزئیات محاسبه با trace ذخیره‌شده یکی باشد
- تأیید گروهی هیچ ردیف هشداردار را نگیرد
