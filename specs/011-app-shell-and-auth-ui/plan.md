# Implementation Plan: پوستهٔ اپ و ورود

**Branch**: `011-app-shell-and-auth-ui` | **Spec**: `specs/011-app-shell-and-auth-ui/spec.md`
**Acceptance**: پایهٔ A34 (رد دسترسی) و A20 (دارایی محلی)

## Summary

صفحهٔ ورود، نشست SPA، پوستهٔ RTL با منوی نقش‌آگاه و حالت‌های خطا را می‌سازد تا محصول برای کاربر واقعی قابل استفاده باشد.

## Technical Context

- بک‌اند: DRF + `django.contrib.auth`؛ مسیرهای `POST /api/auth/login/`, `POST /api/auth/logout/`, `GET /api/auth/csrf/`, `GET /api/accounts/me`
- فرانت: React 19 + TypeScript + Ant Design 6 + react-router-dom 7
- کلاینت API: `frontend/src/api/client.ts` با `credentials: "include"` و هدر `X-CSRFToken`
- بدون کتابخانهٔ جدید

## Constitution Check

| اصل | وضعیت | توضیح |
|---|---|---|
| ۱۰ (دسترسی پیش‌فرض بسته) | PASS | همهٔ مسیرها محافظت‌شده؛ ۴۰۱ پیش‌فرض |
| ۹ (استک مصوب) | PASS | بدون کتابخانهٔ اضافه |
| ۳ (بدون افشای داده) | PASS | پیام ورود بدون افشای وجود حساب |
| A20 (آفلاین) | PASS | دارایی محلی، بدون CDN |

## Phase 0 — تصمیم‌های طراحی

1. **نشست** ← کوکی نشست Django با `HttpOnly`, `SameSite=Lax`, `Secure` در تولید.
2. **CSRF** ← endpoint سبک `GET /api/auth/csrf/` توکن را ست می‌کند؛ هر `POST/PATCH` هدر `X-CSRFToken` می‌فرستد.
3. **منو** ← از `me.permissions` ساخته می‌شود؛ منبع حقیقت، مجوز سرور است و پنهان‌کردن UI جایگزین آن نیست.
4. **مسیرها** ← `ProtectedRoute` با بررسی `me` و مجوز لازم؛ مسیر بازگشت در state ذخیره می‌شود.
5. **تم** ← tokenهای Ant Design از رنگ‌های سند ۲.۱؛ فونت `Vazirmatn` از `@fontsource` محلی.
6. **LTR داخل RTL** ← کامپوننت `LatinText` با `dir="ltr"` برای شناسه/عدد فنی.

## Phase 1 — طراحی

- **بک‌اند**: `apps/accounts/api/auth.py` (login/logout/csrf)، `AuthEvent` در `apps/accounts/models.py`، تنظیم `SESSION_COOKIE_*` و `CSRF_*`
- **فرانت**: `pages/Login.tsx`, `components/AppShell.tsx`, `components/ProtectedRoute.tsx`, `components/LatinText.tsx`, `api/client.ts`, `api/auth.ts`, `theme.ts`
- **تست‌ها**: `backend/tests/accounts/test_login_flow.py` (ورود/خروج/۴۰۱/CSRF)، تست build فرانت

## Project Structure

```text
backend/apps/accounts/api/auth.py
backend/tests/accounts/test_login_flow.py
frontend/src/{api/client.ts,api/auth.ts,theme.ts}
frontend/src/components/{AppShell.tsx,ProtectedRoute.tsx,LatinText.tsx}
frontend/src/pages/Login.tsx
```

## Risks

| ریسک | کاهش |
|---|---|
| افشای توکن CSRF در URL | توکن فقط کوکی+هدر، نه query |
| پنهان‌کردن منو به‌جای کنترل سرور | permission class سرور + تست ۴۰۳ |
| شکستن مسیرهای موجود | حفظ `/imports` و افزودن پوسته بدون تغییر API |

## Done When

- ورود/خروج/۴۰۱/CSRF با تست واقعی پاس شوند
- منو بر اساس نقش متفاوت باشد و مسیر غیرمجاز ۴۰۳ بدهد
- `npm run build` و بارگذاری بدون درخواست خارجی موفق باشد
