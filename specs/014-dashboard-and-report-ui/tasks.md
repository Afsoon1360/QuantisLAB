# Tasks: داشبورد اول و صفحهٔ گزارش

**Feature**: `specs/014-dashboard-and-report-ui` | **Tests**: درخواست‌شده | **A-cases**: A14, A25 (نمایش/دانلود)

## Phase 1 — Setup

- [ ] T001 [P] ایجاد `backend/tests/dashboard/__init__.py` و fixture دادهٔ ساختگی چند فایل/نتیجه
- [ ] T002 [P] ایجاد `frontend/src/api/dashboard.ts` با تایپ خلاصه و روند
- [ ] T003 افزودن مسیرهای `api/dashboard/` و `api/reports/` به `backend/config/urls.py`

## Phase 2 — Foundational

- [ ] T004 endpoint `GET /api/dashboard/summary/` با شمارش‌های `annotate` در `backend/apps/reporting/api/dashboard.py`
- [ ] T005 endpoint `GET /api/dashboard/qc-trend/?element=` از `QcEvaluation` ثبت‌شده
- [ ] T006 [P] تست: اعداد خلاصه با شمارش فیلترشدهٔ همان فهرست برابر است
- [ ] T007 [P] تست: در نبود داده، خلاصه صفر و روند فهرست خالی برمی‌گرداند

## Phase 3 — US1: داشبورد خلاصه (P1)

- [ ] T008 [US1] `DashboardPage.tsx` با `SummaryCards.tsx` (Statistic) و لینک هر کارت به فهرست فیلترشده
- [ ] T009 [US1] `PendingQueue.tsx` برای صف موارد منتظر اقدام (فایل بدون روش، نگاشت تأییدنشده، نتیجهٔ نیازمند بررسی)
- [ ] T010 [US1] حالت خالی صریح و فارسی برای همهٔ کارت‌ها

## Phase 4 — US2: نمودار روند QC (P2)

- [ ] T011 [US2] `QcTrendChart.tsx` با انتخاب عنصر و رسم از دادهٔ ثبت‌شده (بدون خط صفر ساختگی)
- [ ] T012 [P] [US2] تست: عنصر بدون QC → پیام «داده‌ای نیست» و بدون نمودار

## Phase 5 — US3: صفحهٔ گزارش (P1)

- [ ] T013 [US3] `ReportsPage.tsx` با جدول شماره/نسخه/نوع/وضعیت/زمان و دکمهٔ ساخت گزارش
- [ ] T014 [US3] اتصال ساخت گزارش به `POST /api/reports` فقط برای نتایج تأییدشده
- [ ] T015 [US3] دانلود با `FileResponse`، بررسی مجوز و ثبت رویداد (بدون افشای مسیر)
- [ ] T016 [P] [US3] تست: کاربر غیرمجاز → ۴۰۳ برای ساخت و دانلود
- [ ] T017 [P] [US3] تست: نسخهٔ قبلی پس از ساخت نسخهٔ جدید قابل دانلود و بدون تغییر است

## Phase 6 — Polish

- [ ] T018 اجرای `pytest tests/dashboard tests/reporting -q` و `npm run build` و ثبت نتیجه
- [ ] T019 بازبینی صفحه با fixture ساختگی (نه دادهٔ واقعی)
- [ ] T020 به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` و `WORK_LOG.md`

## Dependencies

`T001–T007` → `T008–T010` → `T011–T012` → `T013–T017` → `T018–T020`

**وابستگی بیرونی:** ۰۰۵ (ارزیابی QC برای روند)، ۰۰۶ (گزارش/خروجی)، ۰۱۱ (پوسته و ورود).

## Parallel Examples

- T002، T006، T007، T012، T016، T017 مستقل → موازی.

## MVP

US1 + US3 (داشبورد خلاصه و صفحهٔ گزارش): ارزش روزمره و دسترسی به خروجی.
