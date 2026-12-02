# Implementation Plan: فهرست دستگاه و برچسب‌ها

**Branch**: `018-device-list-and-labels` | **Spec**: `specs/018-device-list-and-labels/spec.md`
**Acceptance**: A18 (بخش عملیاتی)، Q15 — شماره‌گذاری A15 در پلن ۰۰۷

## Summary

خروجی CSV/XLSX فهرست شناسه‌ها برای نرم‌افزار دستگاه، کپی سریع کد و برچسب قابل چاپ با QR/بارکد را می‌سازد؛ همه محلی و بدون سرویس خارجی.

## Technical Context

- بک‌اند: DRF + `openpyxl` (موجود) برای XLSX و `csv` استاندارد
- فرانت: Ant Design (Button, Modal) + تولید QR/بارکد در مرورگر با کتابخانهٔ محلی
- قالب در `apps/samples/export/device_list.py`
- کتابخانهٔ QR فقط پس از تأیید در Phase 0 اضافه می‌شود

## Constitution Check

| اصل | وضعیت | توضیح |
|---|---|---|
| ۳ (بدون تغییر داده) | PASS | خروجی فقط‌خواندنی |
| ۹ (استک مصوب) | PASS | کتابخانهٔ سبک محلی، بدون CDN |
| ۱۰ (دسترسی بسته) | PASS | خروجی با مجوز و رویداد |
| A20 (آفلاین) | PASS | همهٔ دارایی‌ها محلی |

## Phase 0 — تصمیم‌های طراحی

1. **قالب** ← `DeviceListTemplate` نسخه‌دار با ستون‌های `acceptance_code`, `lab_no`, `sample_type`, `requested_elements`.
2. **برچسب هشدار** ← ستون/فیلد ثابت در فایل و متن در UI، نه یادداشت اختیاری.
3. **QR/بارکد** ← کتابخانهٔ سبک محلی؛ اگر مجوز/حجم مشکل داشت، فقط کد متنی و کپی.
4. **باطل‌شده** ← پیش‌فرض «حذف از فهرست + گزارش شمار حذف‌شده»؛ تصمیم نهایی با مسئول فنی.
5. **بازه** ← انتخاب بازهٔ تاریخ/وضعیت و ثبت `DeviceListExport`.

## Phase 1 — طراحی

- **بک‌اند**: `apps/samples/export/device_list.py`, `api/device_list.py`, مدل `DeviceListTemplate`/`DeviceListExport`
- **فرانت**: `pages/samples/DeviceListPanel.tsx`, `LabelPreview.tsx`, `CopyCodeButton.tsx`
- **تست‌ها**: `backend/tests/samples/test_device_list_export.py` (ستون‌ها، ترتیب، برچسب، باطل‌شده)، تست نبود URL خارجی در برچسب

## Project Structure

```text
backend/apps/samples/export/device_list.py
backend/apps/samples/api/device_list.py
backend/tests/samples/test_device_list_export.py
frontend/src/pages/samples/{DeviceListPanel.tsx,LabelPreview.tsx,CopyCodeButton.tsx}
```

## Risks

| ریسک | کاهش |
|---|---|
| قالب اشتباه باعث خطای دستگاه شود | برچسب «نیازمند آزمون دستگاه» + نسخه‌دار بودن |
| کتابخانهٔ QR به CDN وصل شود | بررسی `dist` + تست نبود `http` خارجی |
| باطل‌شده‌ها در فهرست بمانند | فیلتر صریح + شمارش در گزارش صادرشده |

## Done When

- فهرست CSV/XLSX با ستون‌های پایدار و برچسب هشدار تولید شود
- کپی کد و برچسب چاپی بدون اینترنت کار کند
- تغییر قالب فقط با مجوز و نسخهٔ جدید ممکن باشد
