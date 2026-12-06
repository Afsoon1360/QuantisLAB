# Tasks: داشبورد اول و صفحهٔ گزارش

**Feature**: `specs/014-dashboard-and-report-ui` | **Tests**: درخواست‌شده | **A-cases**: A14, A25 (نمایش/دانلود)

## Phase 1 — Setup

- [x] T001 [P] ایجاد `backend/tests/dashboard/__init__.py` و fixture دادهٔ ساختگی چند فایل/نتیجه — `tests/dashboard/fixtures.py` (فایل خطای پارس، فایل با کد بی‌تطبیق، فایل با نگاشت تأییدشده، QC قبول/رد؛ همه با نام `synthetic-*`).
- [x] T002 [P] ایجاد `frontend/src/api/dashboard.ts` با تایپ خلاصه و روند — به‌همراه `frontend/src/api/reports.ts` برای فهرست/ساخت گزارش.
- [x] T003 افزودن مسیرهای `api/dashboard/` و `api/reports/` به `backend/config/urls.py` — `apps/reporting/api/dashboard_urls.py` و `apps/reporting/api/report_urls.py`.

## Phase 2 — Foundational

- [x] T004 endpoint `GET /api/dashboard/summary/` با شمارش‌های `annotate` در `backend/apps/reporting/api/dashboard.py` — شش کارت و `counts`/`pending`؛ همه با `QuerySet.count()` روی دیتابیس.
- [x] T005 endpoint `GET /api/dashboard/qc-trend/?element=` از `QcEvaluation` ثبت‌شده — فهرست عناصر موجود + نقاط ثبت‌شده (حداکثر ۵۰۰).
- [x] T006 [P] تست: اعداد خلاصه با شمارش فیلترشدهٔ همان فهرست برابر است — `tests/dashboard/test_summary_counts.py::test_summary_numbers_match_the_destination_lists`.
- [x] T007 [P] تست: در نبود داده، خلاصه صفر و روند فهرست خالی برمی‌گرداند — `tests/dashboard/test_empty_state.py` (۴ تست).

## Phase 3 — US1: داشبورد خلاصه (P1)

- [x] T008 [US1] `DashboardPage.tsx` با `SummaryCards.tsx` (Statistic) و لینک هر کارت به فهرست فیلترشده — مسیر `/` صفحهٔ اول شد؛ منوی «داشبورد» اضافه شد.
- [x] T009 [US1] `PendingQueue.tsx` برای صف موارد منتظر اقدام — سه صف: فایل بدون روش مصوب، نگاشت تأییدنشده، نتیجهٔ نیازمند بررسی؛ سقف ۲۰ مورد با اعلام بریدگی.
- [x] T010 [US1] حالت خالی صریح و فارسی برای همهٔ کارت‌ها — صفر نمایش داده می‌شود و هر صف خالی `Empty` فارسی دارد؛ تست `test_summary_is_all_zero_without_data`.

## Phase 4 — US2: نمودار روند QC (P2)

- [x] T011 [US2] `QcTrendChart.tsx` با انتخاب عنصر و رسم از دادهٔ ثبت‌شده (بدون خط صفر ساختگی) — Recharts با `connectNulls=false` و حذف نقاط بی‌مقدار.
- [x] T012 [P] [US2] تست: عنصر بدون QC → پیام «داده‌ای نیست» و بدون نمودار — `test_qc_trend.py::test_trend_of_an_element_without_qc_is_empty` (API) + `Empty` در کامپوننت.

## Phase 5 — US3: صفحهٔ گزارش (P1)

- [x] T013 [US3] `ReportsPage.tsx` با جدول شماره/نسخه/نوع/وضعیت/زمان و دکمهٔ ساخت گزارش — به‌همراه سازنده (`issued_by`)، برچسب مجموعه و لینک دانلود.
- [x] T014 [US3] اتصال ساخت گزارش به `POST /api/reports` فقط برای نتایج تأییدشده — فقط مجموعه‌هایی با `approved_versions > 0` در انتخاب‌گر؛ دکمه برای نقش بی‌مجوز پنهان است.
- [x] T015 [US3] دانلود با `FileResponse`، بررسی مجوز و ثبت رویداد (بدون افشای مسیر) — همان `ReportDownload` پلن ۰۰۶ روی `/api/reports/<pk>/download/`.
- [x] T016 [P] [US3] تست: کاربر غیرمجاز → ۴۰۳ برای ساخت و دانلود — `tests/reporting/test_report_download_auth.py` (اپراتور برای ساخت، کاربر بدون نقش برای دانلود).
- [x] T017 [P] [US3] تست: نسخهٔ قبلی پس از ساخت نسخهٔ جدید قابل دانلود و بدون تغییر است — همان فایل، `test_previous_revision_stays_downloadable_and_unchanged`.

## Phase 6 — Polish

- [x] T018 اجرای `pytest tests/dashboard tests/reporting -q` و `npm run build` و ثبت نتیجه — `pytest tests -q` → **356 passed**؛ `pytest tests/dashboard tests/reporting -q` → 42 passed؛ ruff و `manage.py check` پاس؛ `npm run build` موفق.
- [x] T019 بازبینی صفحه با fixture ساختگی (نه دادهٔ واقعی) — کارت‌ها، صف‌ها و روند با پاسخ واقعی API روی `tests/dashboard/fixtures.py` بررسی شد؛ صفحه در مرورگر باز و کلیک نشد (در `WORK_LOG` بخش ۲۶ ثبت شد).
- [x] T020 به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` و `WORK_LOG.md` — به‌همراه `FEATURE_INDEX.md`، `TEST_MATRIX.md` و `SCIENTIFIC_DECISIONS_PENDING_FA.md`.

## Dependencies

`T001–T007` → `T008–T010` → `T011–T012` → `T013–T017` → `T018–T020`

**وابستگی بیرونی:** ۰۰۵ (ارزیابی QC برای روند)، ۰۰۶ (گزارش/خروجی)، ۰۱۱ (پوسته و ورود).

## Parallel Examples

- T002، T006، T007، T012، T016، T017 مستقل → موازی.

## MVP

US1 + US3 (داشبورد خلاصه و صفحهٔ گزارش): ارزش روزمره و دسترسی به خروجی.

---

## انحراف‌های اجرا (۶ دسامبر ۲۰۲۶)

1. **صفحهٔ `/qc` به پلن اضافه شد** — دو کارت «QC قبول/رد» باید فهرست مقصد داشته باشند (FR-002) و هیچ فهرست سراسری ارزیابی QC وجود نداشت؛ `GET /api/dashboard/qc-evaluations/` و `pages/qc/QcEvaluationsPage.tsx` ساخته شد. این مسیر در ساختار پلن نبود.
2. **فیلتر سمت سرور روی فهرست فایل‌ها** — برای اینکه عدد هر کارت با فهرست مقصد برابر بماند، `/api/imports/files?filter=parse_failed|unmapped|no_method` اضافه شد؛ فیلتر در مرورگر انجام نمی‌شود.
3. **کارت «کدهای بی‌تطبیق» فایل‌محور است** — شمار **فایل‌هایی** که دست‌کم یک کد بدون نگاشت تأییدشده دارند، نه شمار کدها؛ فقط این تعریف با فهرست مقصد (`/imports?filter=unmapped`) برابر می‌ماند. متن کارت این را صریح می‌گوید.
4. **کارت «موارد منتظر بررسی» به صف همان صفحه پیوند می‌خورد** — فهرست بازبینی فعلی نوبت‌محور است و شمار سراسری با شمار یک نوبت برابر نمی‌شد؛ کارت به لنگر `#pending-queue` پیوند دارد و عدد و صف از یک endpoint می‌آیند.
5. **مسیرهای گزارش** — `GET/POST /api/reports/` و `GET /api/reports/<pk>/download/`؛ مسیرهای پلن ۰۰۶ (`/api/reporting/reports/…`) برای سازگاری باقی ماند و منطق دوباره نوشته نشد.
6. **`ResultSetList` شمار `approved_versions` گرفت** — تا انتخاب‌گر ساخت گزارش فقط مجموعه‌های تأییدشده را نشان دهد (T014).
7. **`/review` پارامترهای `run` و `filter` را می‌خواند** — تا پیوند صف داشبورد با همان فیلتر باز شود.
