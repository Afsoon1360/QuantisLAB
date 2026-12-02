# Tasks: پوستهٔ اپ و ورود

**Feature**: `specs/011-app-shell-and-auth-ui` | **Tests**: درخواست‌شده | **A-cases**: پایهٔ A34، A20

## Phase 1 — Setup

- [ ] T001 افزودن `SESSION_COOKIE_HTTPONLY`, `SESSION_COOKIE_SAMESITE`, `CSRF_COOKIE_*` به `backend/config/settings.py`
- [ ] T002 [P] ایجاد `backend/tests/accounts/test_login_flow.py`
- [ ] T003 [P] ایجاد `frontend/src/api/client.ts` با `credentials: "include"` و هدر CSRF

## Phase 2 — Foundational

- [ ] T004 مدل `AuthEvent` (ورود موفق/ناموفق/خروج، کاربر، زمان، نشانی) در `backend/apps/accounts/models.py`
- [ ] T005 API `POST /api/auth/login/`, `POST /api/auth/logout/`, `GET /api/auth/csrf/` در `backend/apps/accounts/api/auth.py`
- [ ] T006 [P] تست: درخواست API بدون نشست → ۴۰۱ JSON
- [ ] T007 [P] تست: `POST` بدون توکن CSRF → ۴۰۳ و بدون تغییر داده

## Phase 3 — US1: ورود و خروج (P1)

- [ ] T008 [P] [US1] تست ورود موفق/ناموفق و ثبت `AuthEvent` بدون گذرواژه
- [ ] T009 [US1] صفحهٔ `frontend/src/pages/Login.tsx` با فرم فارسی، حالت بارگذاری و پیام خطای روشن
- [ ] T010 [US1] مسیر بازگشت پس از ورود و هدایت به ورود در انقضای نشست

## Phase 4 — US2: پوسته و منوی نقش‌آگاه (P1)

- [ ] T011 [US2] `frontend/src/components/AppShell.tsx` با Layout، منوی راست و هدر (نام کاربر، خروج)
- [ ] T012 [US2] `frontend/src/components/ProtectedRoute.tsx` با بررسی نشست و مجوز مسیر
- [ ] T013 [P] [US2] تست: منوی `operator` بدون تنظیمات قواعد و ۴۰۳ روی مسیر مستقیم
- [ ] T014 [US2] صفحه‌های ۴۰۱/۴۰۳/۵۰۰ فارسی در `frontend/src/pages/errors/`

## Phase 5 — US3: ظاهر RTL و محلی (P2)

- [ ] T015 [US3] `frontend/src/theme.ts` با tokenهای رنگ سند و `ConfigProvider` RTL فارسی
- [ ] T016 [US3] `frontend/src/components/LatinText.tsx` با `dir="ltr"` برای شناسه/عدد فنی
- [ ] T017 [P] [US3] بررسی نبود `http` خارجی در `frontend/dist` پس از `npm run build`

## Phase 6 — Polish

- [ ] T018 اجرای `pytest tests/accounts -q` و `npm run build` و ثبت نتیجه
- [ ] T019 به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` و `WORK_LOG.md`

## Dependencies

`T001–T007` → `T008–T010` → `T011–T014` → `T015–T017` → `T018–T019`

**وابستگی بیرونی:** ماتریس مجوز از پلن ۰۰۹.

## Parallel Examples

- T002، T006، T007، T013، T017 مستقل → موازی.

## MVP

US1 + US2 (T001–T014): ورود امن و پوستهٔ نقش‌آگاه؛ پیش‌نیاز همهٔ صفحه‌های بعدی.
