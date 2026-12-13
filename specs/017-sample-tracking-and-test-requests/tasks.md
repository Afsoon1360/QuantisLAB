# Tasks: پیگیری نمونه و درخواست آزمون

**Feature**: `specs/017-sample-tracking-and-test-requests` | **Tests**: درخواست‌شده | **A-cases**: A17, A18 (A21 در پلن ۰۰۷)
**وضعیت:** ۲۲/۲۲ انجام شد (۶ دسامبر ۲۰۲۶).

## Phase 1 — Setup

- [x] T001 [P] ایجاد `backend/tests/samples/test_test_requests.py` و `test_status_transitions.py` — همچنین `test_search.py` و `test_no_delete_with_history.py`
- [x] T002 [P] ایجاد `frontend/src/api/samples.ts`
- [x] T003 افزودن مسیرهای `api/samples/requests`, `api/samples/search` به `apps/samples/api/urls.py` — مسیرها: `samples/search/`، `samples/<pk>/requests/`، `samples/<pk>/status/`، `samples/<pk>/void/`، `samples/<pk>/case/`، `samples/<pk>/`، `cases/<pk>/`، `test-types/`

## Phase 2 — Foundational

- [x] T004 مدل `TestRequest` (نمونه، نوع آزمون، روش، عناصر درخواستی، وضعیت) — با `element_warning` و `duplicate_confirmed`
- [x] T005 مدل `SampleStatusEvent` (وضعیت قبلی/جدید، کاربر، زمان، علت) — فقط‌افزودنی
- [x] T006 نقشهٔ گذار مجاز وضعیت در `apps/samples/services/status.py` — در `apps/samples/services/tracking.py` قرار گرفت (`STATUS_FLOW`، `BACKWARD_FLOW`)
- [x] T007 مهاجرت `makemigrations samples` و بازبینی — `0002_sample_status_sample_void_reason_sample_voided_at_and_more.py`
- [x] T008 [P] تست: عنصر ناشناخته در درخواست → رد (`test_an_unknown_element_without_a_method_is_refused`، `test_an_element_from_another_method_is_refused`)
- [x] T009 [P] تست: حذف نمونه دارای سابقه ممنوع و باطل‌سازی مجاز (`test_no_delete_with_history.py`)

## Phase 3 — US1: درخواست آزمون (P1)

- [x] T010 [US1] API `POST/GET /api/samples/{id}/requests` با اعتبارسنجی عناصر از فهرست روش
- [x] T011 [US1] هشدار درخواست تکراری و نیاز به تأیید صریح — کد `duplicate_request`، تأیید با `confirm_duplicate`
- [x] T012 [P] [US1] تست: دو درخواست متفاوت برای یک نمونه و نمایش هر دو در نمای نمونه

## Phase 4 — US2: وضعیت و تاریخچه (P1)

- [x] T013 [US2] سرویس `transition_status(...)` با بررسی گذار مجاز و ثبت رویداد
- [x] T014 [US2] API `POST /api/samples/{id}/status`
- [x] T015 [P] [US2] تست: گذار مجاز ثبت می‌شود؛ گذار نامجاز ۴۰۹
- [x] T016 [P] [US2] تست: بازگشت از «گزارش‌شده» فقط با دلیل و مجوز ویژه

## Phase 5 — US3: جست‌وجو و پرونده (P2)

- [x] T017 [US3] جست‌وجو با کد پذیرش/شناسهٔ خام/عنوان پروژه با ایندکس و صفحه‌بندی — برش `limit=50` و ایندکس‌های موجود مدل
- [x] T018 [US3] نمای پرونده با شمار وضعیت‌ها و فهرست نمونه‌ها — شمارش با `status_counts` در سرور
- [x] T019 [P] [US3] تست: شناسهٔ نگاشت‌نشده با پرچم صریح در نتیجه می‌آید

## Phase 6 — UI و Polish

- [x] T020 صفحه‌های `SampleList.tsx`, `SampleDetail.tsx`, `SampleForm.tsx`, `CaseView.tsx`
- [x] T021 اجرای `pytest tests/samples -q` و `npm run build` و ثبت نتیجه — 43 passed، build موفق
- [x] T022 به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` و `WORK_LOG.md`

## انحراف‌ها و تصمیم‌های اجرا

1. **جای سرویس** — نقشهٔ گذار و سرویس‌ها در `apps/samples/services/tracking.py` است، نه `status.py`؛ `reception.py` دست‌نخورده ماند.
2. **وضعیت روی خود نمونه** — `Sample.status` با شش مقدار (شامل `voided`) اضافه شد؛ حذف فیزیکی همچنان رد می‌شود.
3. **باطل‌سازی جدا** — `POST .../void/` با مجوز علمی و دلیل اجباری؛ نمونهٔ گزارش‌شده باطل نمی‌شود (`reported_not_voidable`).
4. **درخواست بدون عنصر** — ذخیره می‌شود ولی با `element_warning=true`، طبق گزینهٔ دوم سناریوی ۲.
5. **فهرست نوع آزمون** — `GET /api/samples/test-types/` اضافه شد چون مسیر `labconfig` فقط برای مدیر سامانه بود و اپراتور نمی‌توانست فرم را پر کند.
6. **پروندهٔ خودکار** — `ensure_case` با کد `AUTO-<reception_number>` و رویداد `case_changed`؛ فراخوانی از `GET .../case/`.
7. **فرم درخواست** — عناصر به‌صورت برچسب آزاد وارد می‌شوند و سرور اعتبارسنجی می‌کند؛ فهرست عناصر روش هنوز برای اپراتور باز نیست.

## Dependencies

`T001–T009` → `T010–T012` → `T013–T016` → `T017–T019` → `T020–T022`

**وابستگی بیرونی:** ۰۰۷ (پذیرش/شماره)، ۰۱۰ (عناصر روش)، ۰۱۱ (پوسته).

## Parallel Examples

- T001، T002، T008، T009، T012، T015، T016، T019 مستقل → موازی.

## MVP

US1 + US2 (تا T016): درخواست آزمون و پیگیری وضعیت؛ پیش‌نیاز پیگیری روزمره.
