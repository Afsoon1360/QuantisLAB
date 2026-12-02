# Implementation Plan: پنل قواعد و تنظیمات علمی

**Branch**: `012-rules-config-ui` | **Spec**: `specs/012-rules-config-ui/spec.md`
**Acceptance**: A26, A32, A34 (تجربهٔ کاربری) و A04 (ورود دادهٔ مرجع)

## Summary

رابط کاربری مدیریت روش‌ها، قواعد QC/تصحیح و مواد مرجع را با فرم‌های محدود، پیش‌نمایش عددی و گردش تأیید می‌سازد؛ بدون هیچ فرمول آزاد و بدون امکان ویرایش نسخهٔ مصوب.

## Technical Context

- فرانت: React 19 + TypeScript + Ant Design 6 (Form, Table, Tabs, Modal, Alert)
- API موجود از ۰۰۴: `/api/rules/methods`, `/qc`, `/corrections`, `/reference-materials`, `.../approve`, `.../new-draft`, `.../execution-mode`
- API جدید این پلن: `POST /api/rules/preview` (پیش‌نمایش عددی با ورودی ساختگی و بدون نوشتن رکورد)
- بدون کتابخانهٔ جدید

## Constitution Check

| اصل | وضعیت | توضیح |
|---|---|---|
| ۴/۵ (بدون حد پیش‌فرض، پیش‌فرض off) | PASS | فرم هیچ مقدار پیش‌فرض علمی نمی‌گذارد |
| ۷ (نسخه‌دار و تغییرناپذیر) | PASS | ویرایش مصوب رد می‌شود؛ تغییر = نسخهٔ جدید |
| ۸ (آزمون صریح) | PASS | A26/A32/A34 با تست API و بازبینی UI |
| ۱۰ (دسترسی بسته) | PASS | تأیید در سرور و UI محدود به `technical_manager` |

## Phase 0 — تصمیم‌های طراحی

1. **فرم محدود** ← فیلدها از سریالایزر whitelist ۰۰۴ ساخته می‌شوند؛ هیچ `textarea` برای فرمول.
2. **پیش‌نمایش** ← endpoint خالص و بی‌اثر (`preview`) که فقط محاسبه می‌کند و برچسب «نمونهٔ آموزشی» برمی‌گرداند.
3. **تعارض** ← فراخوانی `detect_conflicts` پیش از فعال‌سازی دکمهٔ تأیید و نمایش دلیل.
4. **هم‌زمانی** ← ارسال `updated_at`/`revision` و رد ذخیرهٔ کهنه با ۴۰۹.
5. **دسترسی UI** ← دکمهٔ تأیید از `me.permissions`؛ سرور همچنان منبع حقیقت است.

## Phase 1 — طراحی

- **فرانت**: `pages/settings/RulesPage.tsx`, `MethodVersionForm.tsx`, `QcRuleTable.tsx`, `CorrectionRuleTable.tsx`, `ReferenceMaterialPage.tsx`, `RulePreviewPanel.tsx`, `api/rules.ts`
- **بک‌اند**: `apps/rules/api/preview.py` و مسیر آن؛ بدون تغییر مدل
- **تست‌ها**: `backend/tests/rules/test_preview_endpoint.py` (بی‌اثر بودن و دقت Decimal)، تست دسترسی تأیید، بازبینی صفحه با fixture ساختگی

## Project Structure

```text
frontend/src/pages/settings/{RulesPage.tsx,MethodVersionForm.tsx,QcRuleTable.tsx,CorrectionRuleTable.tsx,ReferenceMaterialPage.tsx,RulePreviewPanel.tsx}
frontend/src/api/rules.ts
backend/apps/rules/api/preview.py
backend/tests/rules/test_preview_endpoint.py
```

## Risks

| ریسک | کاهش |
|---|---|
| پیش‌نمایش، رکورد رسمی بسازد | endpoint فقط‌خواندنی + تست بی‌اثری |
| فرم بیش از حد آزاد شود | فیلدهای whitelist + تست فیلد ناشناخته |
| تأیید بدون دیدن اثر | پیش‌نمایش اجباری پیش از فعال‌شدن دکمه |

## Done When

- تغییر حد از UI → نسخهٔ پیش‌نویس، بدون تغییر کد و بدون اثر بر نسخهٔ مصوب
- تأیید فقط با نقش فنی و با رویداد
- پیش‌نمایش هیچ رکوردی نمی‌نویسد
