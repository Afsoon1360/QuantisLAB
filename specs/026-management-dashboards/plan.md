# Implementation Plan: داشبوردهای مدیریتی (026)

- `apps/reporting/api/dashboard.py`: پنج تابع payload و پنج view با `CanUseImports`، همه با `QuerySet.count()`/`aggregate` و بدون محاسبه علمی.
- `apps/reporting/api/dashboard_urls.py`: مسیرهای تازه.
- فرانت: `api/dashboard.ts` (تایپ‌ها/فراخوانی‌ها)، `pages/dashboard/ManagementDashboardsPage.tsx` (Tabs + کارت + فهرست)، مسیر `/dashboards` و آیتم منو با `results.approve`.
- تست: `backend/tests/dashboard/test_management_dashboards.py` با fixture ساختگی موجود و حالت خالی.
