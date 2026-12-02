# Implementation Plan: داشبورد اول و صفحهٔ گزارش

**Branch**: `014-dashboard-and-report-ui` | **Spec**: `specs/014-dashboard-and-report-ui/spec.md`
**Acceptance**: A14، A25 (نمایش/دانلود)، بند ۱۰ (داشبورد از دادهٔ واقعی)

## Summary

خلاصهٔ داشبورد از دادهٔ واقعی، صف کارهای منتظر اقدام، نمودار روند QC برای عنصر انتخاب‌شده و صفحهٔ گزارش با ساخت/دانلود نسخه‌ها را می‌سازد.

## Technical Context

- بک‌اند: `GET /api/dashboard/summary/`, `GET /api/dashboard/qc-trend/?element=`, فهرست/ساخت گزارش از ۰۰۶
- فرانت: React 19 + Ant Design 6 (Statistic, Card, List, Table) + Recharts
- جمع‌بندی سمت سرور با `aggregate`/`annotate`؛ بدون محاسبه در مرورگر
- بدون کتابخانهٔ جدید (Recharts از قبل در `package.json`)

## Constitution Check

| اصل | وضعیت | توضیح |
|---|---|---|
| ۳ (داده واقعی) | PASS | همهٔ اعداد از دیتابیس؛ حالت خالی صریح |
| ۴ (بدون ادعای علمی) | PASS | روند QC فقط نمایش دادهٔ ثبت‌شده است |
| ۷ (گزارش تغییرناپذیر) | PASS | نسخه‌های قبلی حفظ و قابل دانلود |
| ۱۰ (دسترسی بسته) | PASS | دانلود و ساخت گزارش با مجوز + رویداد |

## Phase 0 — تصمیم‌های طراحی

1. **خلاصه** ← یک endpoint با شمارش‌های مستقل و بازهٔ زمانی اختیاری؛ همه با `annotate` در دیتابیس.
2. **پیوند کارت** ← هر کارت `href` به فهرست با همان فیلتر (`?filter=parse_error`).
3. **حالت خالی** ← `Empty` با پیام فارسی؛ هیچ نمودار با دادهٔ صفر رسم نمی‌شود.
4. **روند QC** ← از `QcEvaluation` ثبت‌شده؛ معیار (Recovery%/Bias) با نام صریح.
5. **گزارش** ← فهرست از ۰۰۶؛ ساخت فقط برای نتایج تأییدشده؛ دانلود با `FileResponse` و رویداد.

## Phase 1 — طراحی

- **بک‌اند**: `apps/reporting/api/dashboard.py` (summary + qc-trend)، `apps/reporting/api/reports.py` (list/create/download)
- **فرانت**: `pages/dashboard/DashboardPage.tsx`, `SummaryCards.tsx`, `QcTrendChart.tsx`, `PendingQueue.tsx`, `pages/reports/ReportsPage.tsx`, `api/dashboard.ts`
- **تست‌ها**: `backend/tests/dashboard/test_summary_counts.py`, `test_empty_state.py`, `backend/tests/reporting/test_report_download_auth.py`

## Project Structure

```text
backend/apps/reporting/api/{dashboard.py,reports.py}
backend/tests/dashboard/
backend/tests/reporting/test_report_download_auth.py
frontend/src/pages/dashboard/{DashboardPage.tsx,SummaryCards.tsx,QcTrendChart.tsx,PendingQueue.tsx}
frontend/src/pages/reports/ReportsPage.tsx
frontend/src/api/dashboard.ts
```

## Risks

| ریسک | کاهش |
|---|---|
| عدد داشبورد با فهرست نخواند | همان فیلتر در هر دو مسیر + تست برابری |
| کندی با داده زیاد | جمع‌بندی و ایندکس دیتابیس، بدون حلقهٔ پایتونی |
| نشت فایل با URL حدسی | دانلود با شناسه و بررسی مجوز، بدون مسیر مستقیم |

## Done When

- اعداد داشبورد با فهرست مقصد برابر باشند
- حالت بدون داده صریح و بدون نمودار ساختگی باشد
- دانلود گزارش فقط با مجوز و با رویداد انجام شود
