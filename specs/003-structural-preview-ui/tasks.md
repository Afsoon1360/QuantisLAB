# Tasks: پیش‌نمایش ساختاری RTL

**Feature**: `specs/003-structural-preview-ui` | **Tests**: حداقلی (build + بررسی دستی) | **A-cases**: UX برای A01/A23، بخشی از A13

## Phase 1 — Setup

- [x] T001 [P] افزودن `ConfigProvider` با `direction="rtl"` و locale فارسی در `frontend/src/main.tsx`
- [x] T002 [P] افزودن فونت محلی فارسی به `frontend/src/style.css` و حذف هر منبع خارجی

## Phase 2 — Foundational

- [x] T003 ایجاد کلاینت API با تایپ پاسخ پیش‌نمایش در `frontend/src/api/imports.ts`
- [x] T004 ایجاد کامپوننت برچسب علمی `frontend/src/components/RawDataBadge.tsx` با متن واحد «مقدار خام، بدون اعتبار علمی»
- [x] T005 افزودن مسیرهای ساده `/imports` و `/imports/:id` در `frontend/src/App.tsx`
- [x] T006 اطمینان از وجود `value_state_counts` و `issues` در پاسخ `GET /api/imports/files/{id}/preview` (`backend/apps/imports/api/views.py`)

## Phase 3 — US1: دیدن ساختار بدون ادعای علمی (P1)

- [x] T007 [P] [US1] صفحهٔ فهرست فایل‌ها در `frontend/src/pages/imports/ImportFileList.tsx`
- [x] T008 [US1] کارت وضعیت ۹ شیت در `frontend/src/pages/imports/SheetStatusCards.tsx`
- [x] T009 [US1] خلاصهٔ توزیع `value_state` در `frontend/src/pages/imports/ValueStateSummary.tsx`
- [x] T010 [US1] جدول خطاهای ساختاری با شیت/سلول/شدت در `frontend/src/pages/imports/ParseIssuesTable.tsx`
- [x] T011 [US1] صفحهٔ اصلی پیش‌نمایش با اتصال به API در `frontend/src/pages/imports/ImportPreview.tsx`
- [x] T012 [US1] افزودن `RawDataBadge` به سربرگ صفحه و بالای هر جدول
- [x] T013 [US1] آزمون پذیرش: هیچ عنصر DOM با نقش دکمه و متن «تأیید/انتشار نتیجه» وجود ندارد

## Phase 4 — US2: گذار وضعیت فایل (P2)

- [x] T014 [P] [US2] نمایش زنجیرهٔ وضعیت با تاریخ/کاربر در `frontend/src/pages/imports/FileStatusTimeline.tsx`
- [x] T015 [US2] افزودن فهرست «موارد باقی‌مانده» (شناسه‌های نگاشت‌نشده) به صفحهٔ پیش‌نمایش
- [x] T016 [US2] endpoint تاریخچهٔ گذار وضعیت در `backend/apps/imports/api/views.py` و سرویس مربوطه

## Phase 5 — US3: پیمایش جدول‌های بزرگ (P3)

- [x] T017 [P] [US3] جدول مقادیر با اسکرول دو محور و سرستون چسبان در `frontend/src/pages/imports/ValuesTable.tsx`
- [x] T018 [US3] صفحه‌بندی سمت کلاینت و پیام «نمایش بخشی از ردیف‌ها» در `frontend/src/pages/imports/ImportPreview.tsx`

## Phase 6 — Polish

- [x] T019 اجرای `cd frontend && npm run build` (یا `vite build` در صورت وجود خطای ACL روی `dist`) و `tsc --noEmit`
- [x] T020 [P] بررسی چشمی با fixture ساختگی: A01 (همهٔ ۹ شیت دیده شوند) و A23 (پنج مقدار ویژه با وضعیت خودشان)
- [x] T021 به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` برای پوشش UX و ثبت شواهد

## Dependencies

`T001–T006` → `T007–T013` → `T014–T016` → `T017–T018` → `T019–T021`

## Parallel Examples

- T007، T008، T009، T010 فایل‌های مستقل‌اند → موازی.
- T011 به همهٔ کامپوننت‌های بالا وابسته است.

## MVP

US1 تنها (T001–T013): صفحه‌ای که ساختار فایل را بدون هیچ نتیجه‌گیری علمی نشان می‌دهد.
