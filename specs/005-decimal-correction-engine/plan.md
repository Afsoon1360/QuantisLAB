# Implementation Plan: موتور ارزیابی QC و تصحیح Decimal

**Branch**: `005-decimal-correction-engine` | **Spec**: `specs/005-decimal-correction-engine/spec.md`
**Roadmap**: برش S7 | **Acceptance**: A05, A08, A10, A13, A27, A28, A29, A30, A31, A33

## Summary

موتور محاسباتی که QC را مستقل ارزیابی می‌کند و سپس — فقط در حالت مجاز و با همهٔ گاردها — یک تبدیل از پیش تعریف‌شده را اعمال می‌کند. هر گام با `Decimal` و باقی‌ماندن ردپای کامل. هیچ فرمول آزاد، هیچ برون‌یابی، هیچ حدس.

## Technical Context

- Python 3.13 `decimal.Decimal`؛ بدون numpy/float در مسیر محاسبه
- Django 5.2؛ اپ `backend/apps/engine/`
- وابسته به ویژگی ۰۰۴ (نسخهٔ قواعد) و دادهٔ ۰۰۲ (نوع ردیف و نگاشت)
- تست: pytest با fixture ساختگی و قواعد فرضی مصوب

## Constitution Check

| اصل | وضعیت | توضیح |
|---|---|---|
| ۴ (QC ≠ مجوز تصحیح) | PASS | دو سرویس جدا؛ قبولی QC هرگز ضرب ایجاد نمی‌کند |
| ۵ (`off` پیش‌فرض، `preview` بی‌اثر) | PASS | حالت از نسخهٔ روش خوانده و اعمال می‌شود |
| ۶ (بدون برون‌یابی/بلنک تکراری/صفرسازی) | PASS | گاردهای صریح + تست منفی |
| ۷ (نسخه‌دار) | PASS | هر نتیجه به نسخهٔ روش و قاعده ارجاع دارد |
| ۸ (آزمون صریح) | PASS | ۱۰ شناسهٔ A با تست اختصاصی |
| ۹ (Decimal، بدون موتور آزاد) | PASS | فقط انواع تبدیل مجاز |

## Phase 0 — تصمیم‌های طراحی

1. **ترتیب اجرا** ← `evaluate_qc(reading)` سپس `apply_correction(reading, qc, mode)`؛ خروجی QC هرگز ورودی اجباری تصحیح نیست.
2. **انواع تبدیل مجاز** ← `none`, `fixed_factor`, `qc_factor`, `time_interpolated`, `blank_subtraction`؛ هر یک تابع خالص با گارد.
3. **Decimal** ← `getcontext().prec = 28` در سطح سرویس؛ گردکردن فقط در خروجی نهایی با سیاست روش (`ROUND_HALF_UP` پیش‌فرض و قابل تغییر در روش).
4. **گاردهای `approved_auto`** ← (الف) QC معتبر و در محدوده، (ب) تبدیل تعریف‌شده در روش، (ج) واحد سازگار، (د) بازهٔ کامل و پوشش‌دهنده، (ه) نبود تعارض، (و) کاربر/زمان تأیید نسخه.
5. **برون‌یابی** ← `interpolate(points, t)` فقط اگر `min(t) ≤ t ≤ max(t)`؛ در غیر این صورت `REVIEW_REQUIRED`.
6. **بلنک** ← اگر `method.blank_applied_on_instrument` باشد، `blank_subtraction` از فهرست تبدیل‌های مجاز حذف می‌شود.
7. **خارج از محدودهٔ خطی** ← `is_within_linear_range(value)`؛ در غیر این صورت مقدار خام حفظ و `RETEST_OR_DILUTION_REQUIRED` ثبت می‌شود.
8. **ردپا** ← `CalculationTrace` با فهرست گام‌ها: `{step, input, rule_version, factor, output, unit, note}`.
9. **بازتولیدپذیری** ← ورودی موتور فقط از رکوردهای ذخیره‌شده و نسخه‌های مصوب ساخته می‌شود؛ هیچ وابستگی به زمان اجرا.

## Phase 1 — طراحی

- **سرویس‌ها** (`backend/apps/engine/`):
  - `qc.py` — `evaluate_qc`, `QcOutcome`
  - `corrections.py` — تبدیل‌های مجاز و گاردها
  - `trace.py` — ساخت و ذخیرهٔ ردپا
  - `pipeline.py` — هماهنگ‌کنندهٔ `process_file(file, method_version)`
- **مدل‌ها**: `QcEvaluation`, `CorrectionApplication`, `CalculationTrace`, `ResultValue`
- **API**: `POST /api/processing/files/{id}/run` (با `method_version`)، `GET /api/processing/files/{id}/results`
- **تست‌ها** (`backend/tests/correction/`, `backend/tests/qc/`): `test_accepted_qc_no_multiply.py` (A05)، `test_mode_off.py` (A27)، `test_mode_preview.py` (A28)، `test_mode_approved_auto.py` (A29)، `test_invalid_inputs_stop.py` (A30)، `test_no_extrapolation.py` (A33)، `test_no_double_blank.py` (A08)، `test_out_of_range_retest.py` (A10)، `test_reproducibility.py` (A13)، `test_rule_change_immutability.py` (A31)

## Project Structure

```text
backend/apps/engine/{qc.py,corrections.py,trace.py,pipeline.py,models.py,api/}
backend/tests/{qc,correction,results}/
```

## Risks

| ریسک | کاهش |
|---|---|
| ضرب ناخواسته هنگام قبولی QC | جداسازی سرویس + تست A05/A27 |
| گردکردن میان‌مرحله‌ای | فقط Decimal و گردکردن در خروجی |
| برون‌یابی پنهان در interpolate | گارد بازه + تست A33 |
| انتخاب سلیقه‌ای بین قواعد متناقض | تشخیص تعارض پیش از اجرا |
| نبود دادهٔ واقعی برای A13 | اجرای A13 در وضعیت pending تا تأیید کارشناس |

## Done When

- ۱۰ تست A مرتبط پاس با قواعد فرضی مصوب
- حالت `off` هیچ تغییری در مقدار رسمی ندهد
- هر محاسبه ردپای قابل بازپخش داشته باشد
