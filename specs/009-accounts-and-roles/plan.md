# Implementation Plan: حساب‌ها، نقش‌ها و مجوزها

**Branch**: `009-accounts-and-roles` | **Spec**: `specs/009-accounts-and-roles/spec.md`
**ترتیب اجرا**: پیش از 004 (پیش‌نیاز تأیید قواعد و اصل چشم دوم)

## Summary

سه نقش ثابت با مجوز پیش‌فرض بسته، سرویس اصل چشم دوم (approver ≠ created_by) با override ادمین، و رهگیری تغییر نقش‌ها. این ویژگی پایهٔ مجوز برای ۰۰۴/۰۰۶/۰۰۷ را می‌سازد و تعریف نقش‌ها را از ۰۰۷ بیرون می‌کشد.

## Technical Context

- Django 5.2 auth (groups + permissions)؛ اپ جدید `backend/apps/accounts/`
- DRF permission classes؛ بدون وابستگی جدید
- آزمون با `config/settings_offline.py`

## Constitution Check

| اصل | وضعیت | توضیح |
|---|---|---|
| ۴ (BLOCK/REVIEW) | PASS | بی‌مجوز = رد، نه تلاش مجدد خودکار |
| ۵ (تأیید فنی) | PASS | تأیید فقط با نقش فنی و چشم دوم |
| ۷ (نسخه‌دار) | PASS | تغییر نقش رویداد تغییرناپذیر دارد |
| ۱۰ (default deny) | PASS | FR-002 |

## Phase 0 — تصمیم‌های طراحی

1. **نقش‌ها** ← گروه‌های Django با نام ثابت؛ ثابت‌ها در `backend/apps/accounts/roles.py`.
2. **مجوز سفارشی** ← `IsOperator`, `IsTechnicalManager`, `IsAdmin`, `CanApproveVersion` در `backend/apps/accounts/permissions.py`.
3. **چشم دوم** ← `assert_second_eye(version, actor)`: اگر `actor.pk == version.created_by_id` → رد؛ اگر `actor` ادمین و `reason` معتبر → رویداد override.
4. **تغییر نقش** ← `assign_role(user, role, actor, reason)` فقط با ادمین؛ گارد آخرین ادمین.
5. **رهگیری** ← `RoleAssignmentEvent` (هدف، نقش، اقدام، عامل، زمان، دلیل) و `SecurityEvent` برای ردها.
6. **کاربر غیرفعال** ← `is_active=False` در permission class رد می‌شود.

## Phase 1 — طراحی

- **مدل‌ها**: `RoleAssignmentEvent`, `SecurityEvent`
- **API**: `GET /api/accounts/me`, `GET /api/accounts/users` (admin), `POST /api/accounts/users/{id}/roles`
- **کامپوننت مشترک**: `backend/apps/accounts/roles.py` با `ROLE_OPERATOR`, `ROLE_TECHNICAL_MANAGER`, `ROLE_ADMIN`
- **تست‌ها** (`backend/tests/accounts/`): نقش‌ها و مجوزها، چشم دوم، override ادمین، تغییر نقش، آخرین ادمین، کاربر غیرفعال

## Project Structure

```text
backend/apps/accounts/{roles.py,permissions.py,services.py,models.py,api/}
backend/tests/accounts/
```

## Risks

| ریسک | کاهش |
|---|---|
| تکیه بر پنهان‌کردن دکمه در UI | بررسی سمت سرور + تست 403 |
| تبدیل نقش ادمین به مسیر دور زدن چشم دوم | دلیل اجباری + رویداد + بازبینی |
| تعریف دوگانهٔ نقش در 004 و 007 | منبع واحد `roles.py` و ارجاع بقیه ویژگی‌ها |

## Done When

- هر سه نقش با تست مجوز سنجیده شوند
- چشم دوم و override ادمین تست شوند
- FEATURE_INDEX و ویژگی ۰۰۷ به این ویژگی ارجاع دهند
