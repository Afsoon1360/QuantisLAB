# Tasks: پوستهٔ اپ و ورود

**Feature**: `specs/011-app-shell-and-auth-ui` | **Tests**: انجام شد | **A-cases**: پایهٔ A34، A20

## Phase 1 — Setup

- [x] T001 افزودن `SESSION_COOKIE_HTTPONLY`, `SESSION_COOKIE_SAMESITE`, `CSRF_COOKIE_*` به `backend/config/settings.py` — `SameSite=Lax`، `Secure` فقط بیرون از `DEBUG`، `CSRF_COOKIE_HTTPONLY=True`
- [x] T002 [P] ایجاد `backend/tests/accounts/test_login_flow.py` — ۸ تست
- [x] T003 [P] ایجاد `frontend/src/api/client.ts` با `credentials: "include"` و هدر CSRF — توکن فقط در حافظهٔ ماژول؛ `imports.ts` هم به همین کلاینت منتقل شد

## Phase 2 — Foundational

- [x] T004 مدل `AuthEvent` (ورود موفق/ناموفق/خروج، کاربر، زمان، نشانی) در `backend/apps/accounts/models.py` — فقط‌افزودنی، بدون فیلد گذرواژه/توکن؛ مهاجرت `0003_authevent`
- [x] T005 API `POST /api/auth/login/`, `POST /api/auth/logout/`, `GET /api/auth/csrf/` در `backend/apps/accounts/api/auth.py`
- [x] T006 [P] تست: درخواست API بدون نشست → ۴۰۱ JSON — با `SessionAuthentication401`
- [x] T007 [P] تست: `POST` بدون توکن CSRF → ۴۰۳ و بدون تغییر داده

## Phase 3 — US1: ورود و خروج (P1)

- [x] T008 [P] [US1] تست ورود موفق/ناموفق و ثبت `AuthEvent` بدون گذرواژه
- [x] T009 [US1] صفحهٔ `frontend/src/pages/Login.tsx` با فرم فارسی، حالت بارگذاری و پیام خطای روشن
- [x] T010 [US1] مسیر بازگشت پس از ورود و هدایت به ورود در انقضای نشست — `ProtectedRoute` + `state.from` و پاک‌شدن نشست روی هر ۴۰۱

## Phase 4 — US2: پوسته و منوی نقش‌آگاه (P1)

- [x] T011 [US2] `frontend/src/components/AppShell.tsx` با Layout، منوی راست و هدر (نام کاربر، خروج)
- [x] T012 [US2] `frontend/src/components/ProtectedRoute.tsx` با بررسی نشست و `RequireCapability.tsx` برای مجوز مسیر
- [x] T013 [P] [US2] تست: منوی `operator` بدون تنظیمات قواعد و ۴۰۳ روی مسیر مستقیم — منو از `capabilities` ساخته می‌شود و `rules.approve` فقط برای مسئول فنی/مدیر است؛ سرور همان مسیر را ۴۰۳ می‌دهد
- [x] T014 [US2] صفحه‌های ۴۰۱/۴۰۳/۵۰۰ فارسی در `frontend/src/pages/errors/` — به‌همراه ۴۰۴ و `ErrorBoundary`

## Phase 5 — US3: ظاهر RTL و محلی (P2)

- [x] T015 [US3] `frontend/src/theme.ts` با tokenهای رنگ سند و `ConfigProvider` RTL فارسی
- [x] T016 [US3] `frontend/src/components/LatinText.tsx` با `dir="ltr"` برای شناسه/عدد فنی
- [x] T017 [P] [US3] بررسی نبود `http` خارجی در `frontend/dist` پس از `npm run build` — `index.html` و CSS هیچ منبع خارجی ندارند؛ تنها URLهای باقی‌مانده در JS، فضای‌نام SVG/W3C و پیوند متن خطای React هستند، نه درخواست شبکه

## Phase 6 — Polish

- [x] T018 اجرای `pytest tests/accounts -q` و `npm run build` و ثبت نتیجه — ۸ تست ورود، `tsc --noEmit` + `vite build` موفق
- [x] T019 به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` و `WORK_LOG.md`

## Dependencies

`T001–T007` → `T008–T010` → `T011–T014` → `T015–T017` → `T018–T019`

**وابستگی بیرونی:** ماتریس مجوز از پلن ۰۰۹.

## Parallel Examples

- T002، T006، T007، T013، T017 مستقل → موازی.

## MVP

US1 + US2 (T001–T014): ورود امن و پوستهٔ نقش‌آگاه؛ پیش‌نیاز همهٔ صفحه‌های بعدی.
