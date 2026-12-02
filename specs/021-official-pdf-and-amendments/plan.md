# Implementation Plan: گزارش PDF رسمی

**Branch**: `021-official-pdf-and-amendments` | **Spec**: `specs/021-official-pdf-and-amendments/spec.md`
**Acceptance**: A14 (چیدمان خروجی)، A31 (ثبات نسخهٔ PDF) — نسخه‌بندی گزارش در ۰۰۶

## Summary

تولید PDF فارسی/RTL از `ReportVersion` موجود، با فونت محلی، هش فایل و کنترل دسترسی دانلود. هیچ مدل گزارش یا گردش اصلاحیهٔ جدیدی ساخته نمی‌شود.

## Technical Context

- اپ `backend/apps/reporting/` (۰۰۶) توسعه می‌یابد: `services/pdf.py`
- کتابخانهٔ PDF در Phase 0 انتخاب می‌شود (با آزمون فونت TTF فارسی و RTL)
- فونت `Vazirmatn` از مسیر محلی پروژه
- بدون وابستگی خارجی/CDN

## Constitution Check

| اصل | وضعیت | توضیح |
|---|---|---|
| ۷ (گزارش تغییرناپذیر) | PASS | PDF از نسخهٔ ثابت گزارش ساخته می‌شود |
| ۹ (استک مصوب) | PASS | کتابخانهٔ سبک با تأیید Phase 0 |
| ۱۰ (دسترسی بسته) | PASS | تولید/دانلود با مجوز و رویداد |
| A20 (آفلاین) | PASS | فونت و کتابخانه محلی |

## Phase 0 — تصمیم‌های طراحی

1. **کتابخانه** ← ارزیابی دو گزینه با فونت فارسی و RTL روی fixture؛ انتخاب و ثبت نسخه.
2. **قالب** ← `PdfTemplate` نسخه‌دار (سربرگ، ستون‌ها، متن «پیش‌نویس/رسمی»).
3. **منبع داده** ← فقط `ReportVersion` تأییدشدهٔ ۰۰۶؛ هیچ نسخه‌سازی مجدد.
4. **هش و دانلود** ← `PdfReport` با SHA-256؛ دانلود با مجوز و رویداد.
5. **خطا** ← نبود فونت/قالب → خطای فارسی و بدون فایل ناقص.

## Phase 1 — طراحی

- **بک‌اند**: `apps/reporting/services/pdf.py`, `apps/reporting/api/pdf.py`, مدل `PdfTemplate`/`PdfReport`
- **فرانت**: `frontend/src/pages/reports/PdfExportButton.tsx` (دکمه و فهرست نسخه‌ها)
- **تست‌ها**: `backend/tests/reporting/test_pdf_output.py`, `test_pdf_requires_approval.py`, `test_pdf_version_stability.py`

## Project Structure

```text
backend/apps/reporting/services/pdf.py
backend/apps/reporting/api/pdf.py
backend/tests/reporting/test_pdf_output.py
frontend/src/pages/reports/PdfExportButton.tsx
```

## Risks

| ریسک | کاهش |
|---|---|
| فونت فارسی در PDF شکسته شود | تست متن/تصویر روی خروجی واقعی |
| کتابخانه به سرویس خارجی وصل شود | بررسی نبود درخواست شبکه در تست |
| تکرار منطق نسخه‌بندی گزارش | مصرف مستقیم `ReportVersion` + تست |

## Done When

- PDF فارسی/RTL با فونت محلی از نسخهٔ تأییدشده تولید شود
- هش و صادرکننده ثبت و دانلود با مجوز انجام شود
- نسخهٔ PDF قبلی پس از نسخهٔ جدید ثابت بماند
