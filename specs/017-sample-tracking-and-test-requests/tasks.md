# Tasks: پیگیری نمونه و درخواست آزمون

**Feature**: `specs/017-sample-tracking-and-test-requests` | **Tests**: درخواست‌شده | **A-cases**: A17, A18 (A21 در پلن ۰۰۷)

## Phase 1 — Setup

- [ ] T001 [P] ایجاد `backend/tests/samples/test_test_requests.py` و `test_status_transitions.py`
- [ ] T002 [P] ایجاد `frontend/src/api/samples.ts`
- [ ] T003 افزودن مسیرهای `api/samples/requests`, `api/samples/search` به `apps/samples/api/urls.py`

## Phase 2 — Foundational

- [ ] T004 مدل `TestRequest` (نمونه، نوع آزمون، روش، عناصر درخواستی، وضعیت)
- [ ] T005 مدل `SampleStatusEvent` (وضعیت قبلی/جدید، کاربر، زمان، علت)
- [ ] T006 نقشهٔ گذار مجاز وضعیت در `apps/samples/services/status.py`
- [ ] T007 مهاجرت `makemigrations samples` و بازبینی
- [ ] T008 [P] تست: عنصر ناشناخته در درخواست → رد
- [ ] T009 [P] تست: حذف نمونه دارای سابقه ممنوع و باطل‌سازی مجاز

## Phase 3 — US1: درخواست آزمون (P1)

- [ ] T010 [US1] API `POST/GET /api/samples/{id}/requests` با اعتبارسنجی عناصر از فهرست روش
- [ ] T011 [US1] هشدار درخواست تکراری و نیاز به تأیید صریح
- [ ] T012 [P] [US1] تست: دو درخواست متفاوت برای یک نمونه و نمایش هر دو در نمای نمونه

## Phase 4 — US2: وضعیت و تاریخچه (P1)

- [ ] T013 [US2] سرویس `transition_status(...)` با بررسی گذار مجاز و ثبت رویداد
- [ ] T014 [US2] API `POST /api/samples/{id}/status`
- [ ] T015 [P] [US2] تست: گذار مجاز ثبت می‌شود؛ گذار نامجاز ۴۰۹
- [ ] T016 [P] [US2] تست: بازگشت از «گزارش‌شده» فقط با دلیل و مجوز ویژه

## Phase 5 — US3: جست‌وجو و پرونده (P2)

- [ ] T017 [US3] جست‌وجو با کد پذیرش/شناسهٔ خام/عنوان پروژه با ایندکس و صفحه‌بندی
- [ ] T018 [US3] نمای پرونده با شمار وضعیت‌ها و فهرست نمونه‌ها
- [ ] T019 [P] [US3] تست: شناسهٔ نگاشت‌نشده با پرچم صریح در نتیجه می‌آید

## Phase 6 — UI و Polish

- [ ] T020 صفحه‌های `SampleList.tsx`, `SampleDetail.tsx`, `SampleForm.tsx`, `CaseView.tsx`
- [ ] T021 اجرای `pytest tests/samples -q` و `npm run build` و ثبت نتیجه
- [ ] T022 به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` و `WORK_LOG.md`

## Dependencies

`T001–T009` → `T010–T012` → `T013–T016` → `T017–T019` → `T020–T022`

**وابستگی بیرونی:** ۰۰۷ (پذیرش/شماره)، ۰۱۰ (عناصر روش)، ۰۱۱ (پوسته).

## Parallel Examples

- T001، T002، T008، T009، T012، T015، T016، T019 مستقل → موازی.

## MVP

US1 + US2 (تا T016): درخواست آزمون و پیگیری وضعیت؛ پیش‌نیاز پیگیری روزمره.
