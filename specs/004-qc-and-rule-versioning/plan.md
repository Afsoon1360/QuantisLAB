# Implementation Plan: نسخه‌دارسازی قواعد و گردش تأیید

**Branch**: `004-qc-and-rule-versioning` | **Spec**: `specs/004-qc-and-rule-versioning/spec.md`
**Roadmap**: برش S6 | **Acceptance**: A04, A06, A09, A24, A26, A32, A34 (مدل/مجوز)، A27–A30 (تعریف حالت)

## Summary

قواعد علمی را به موجودیت‌های نسخه‌دار با گردش پیش‌نویس→مصوب→منسوخ تبدیل می‌کند، به‌گونه‌ای که تغییر یک حد نیازی به تغییر کد نداشته باشد، نسخه‌های قبلی دست‌نخورده بمانند و تأیید فقط با نقش مسئول فنی ممکن باشد.

## Technical Context

- Django 5.2 + DRF؛ اپ جدید `backend/apps/rules/`
- PostgreSQL با قیدهای یکتایی و `transaction.atomic` برای تأیید
- مجوز: `django.contrib.auth` groups/permissions؛ نقش `technical_manager`
- بدون کتابخانهٔ جدید

## Constitution Check

| اصل | وضعیت | توضیح |
|---|---|---|
| ۴ (بدون حد پیش‌فرض، BLOCK/REVIEW) | PASS | هیچ مقدار پیش‌فرض علمی در کد؛ همه از نسخهٔ مصوب |
| ۵ (فقط نسخهٔ مصوب، پیش‌فرض off) | PASS | `execution_mode` با پیش‌فرض `off` |
| ۷ (نسخه‌دار و تغییرناپذیر) | PASS | نسخهٔ مصوب قابل ویرایش نیست؛ تغییر = نسخهٔ جدید |
| ۸ (آزمون صریح) | PASS | هر A-case تست اختصاصی دارد |
| ۱۰ (دسترسی پیش‌فرض بسته) | PASS | تأیید فقط با مجوز صریح |

## Phase 0 — تصمیم‌های طراحی

1. **شناسهٔ نسخه** ← `(rule_set, version_number)` یکتا؛ شمارهٔ نسخه فقط افزایشی.
2. **چرخهٔ وضعیت** ← `draft → approved → retired`؛ گذار مجاز فقط رو به جلو با رویداد.
3. **تغییر نسخهٔ مصوب** ← سرویس `create_draft_from(approved_version)` که نسخهٔ جدید با `draft` می‌سازد.
4. **خودتأییدی** ← سیاست پیش‌فرض: تأییدکننده نباید سازندهٔ همان نسخه باشد، مگر با تنظیم صریح مسئول فنی (به‌عنوان پرسش Q جدید ثبت می‌شود).
5. **تعارض** ← تابع `detect_conflicts(version)` روی دامنهٔ (عنصر، سطح، نوع قاعده) و مسدودکردن فعال‌سازی.
6. **حالت اجرا** ← در سطح روش: `off|preview|approved_auto`؛ پیش‌فرض `off` و تغییر فقط با تأیید.
7. **دادهٔ مرجع** ← `ReferenceMaterial` + `ReferenceValue` با واحد و بازهٔ اعتبار؛ نبود مقدار → «نامشخص».

## Phase 1 — طراحی

- **مدل‌ها** (`backend/apps/rules/models.py`): `MethodVersion`, `QcRuleVersion`, `CorrectionRuleVersion`, `RuleApprovalEvent`, `ReferenceMaterial`, `ReferenceValue`
- **سرویس‌ها** (`backend/apps/rules/services.py`): `approve_version`, `retire_version`, `create_draft_from`, `detect_conflicts`, `resolve_active_version`
- **API**:
  - `GET/POST /api/rules/methods` · `POST /api/rules/methods/{id}/approve`
  - `GET/POST /api/rules/qc` · `POST /api/rules/qc/{id}/approve`
  - `GET/POST /api/rules/corrections` · `POST /api/rules/corrections/{id}/approve`
  - `POST /api/rules/reference-materials`
- **قیدها**: `UniqueConstraint(rule_set, version_number)`, `CheckConstraint` برای بازهٔ مثبت و واحد غیرخالی
- **تست‌ها** (`backend/tests/rules/`):
  - `test_rule_versioning.py` (A26): تغییر حد → نسخهٔ جدید، نسخهٔ قبلی ثابت
  - `test_activation_permission.py` (A34): کاربر عادی → 403 + رویداد
  - `test_conflicting_rules.py` (A32): دو قاعدهٔ متناقض → توقف
  - `test_no_default_threshold.py`: هیچ حد پیش‌فرضی در کد نیست
  - `test_reference_missing.py` (A04): نبود مرجع → نامشخص
  - `test_wavelength_policy.py` (A09): طول‌موج مبنا از روش

## Project Structure

```text
backend/apps/rules/
├── models.py
├── services.py
├── permissions.py
├── api/{views.py,urls.py,serializers.py}
└── migrations/
backend/tests/rules/
```

## Risks

| ریسک | کاهش |
|---|---|
| ذخیرهٔ حد پیش‌فرض برای «راحتی» | تست منفی + بازبینی کد |
| ویرایش درجای نسخهٔ مصوب | ممنوعیت در سطح مدل (`save()` گارد) |
| تأیید توسط کاربر عادی | permission class + تست A34 |
| وابستگی به پاسخ Q1–Q9 | ساخت مدل مستقل؛ مقداردهی بعد از تأیید علمی |

## Done When

- A26/A34/A32 با تست واقعی پاس شوند
- هیچ مقدار علمی پیش‌فرض در کد نباشد
- نسخهٔ مصوب در برابر ویرایش محافظت شود
