# Implementation Plan: نتیجهٔ نسخه‌دار و خروجی XLSX

**Branch**: `006-report-export` | **Spec**: `specs/006-report-export/spec.md`
**Roadmap**: برش S8 | **Acceptance**: A14, A19, A25, A31 (+ آمادگی A13)

## Summary

نتیجهٔ محاسباتی را به یک سند قابل بازبینی و تأیید تبدیل می‌کند و از آن دو خروجی XLSX (مشتری/داخلی) با ساختار ثابت و نسخه‌دار می‌سازد. انتشار یک‌طرفه است: بعد از انتشار، فقط نسخهٔ جدید.

## Technical Context

- Django 5.2 + DRF؛ اپ `backend/apps/reporting/`
- تولید XLSX با `openpyxl` (موجود در وابستگی‌ها)
- خواندن نتایج از اپ `engine` (ویژگی ۰۰۵)
- بدون کتابخانهٔ قالب‌بندی جدید

## Constitution Check

| اصل | وضعیت | توضیح |
|---|---|---|
| ۳ (provenance) | PASS | هر سلول به مقدار/قرائت/فایل مبدأ ارجاع دارد |
| ۷ (نسخه‌دار، منتشرشده تغییرناپذیر) | PASS | `ReportVersion` با فایل ذخیره‌شده و هش |
| ۸ (آزمون صریح) | PASS | A14/A19/A25/A31 تست اختصاصی |
| ۱۰ (بی‌نام‌سازی، بدون افشا) | PASS | حذف نام شخص در خروجی مشتری |

## Phase 0 — تصمیم‌های طراحی

1. **نسخه‌دارکردن نتیجه** ← `ResultVersion(result_set, version_number, status, reason, actor, at)`؛ نسخهٔ تأییدشده قابل ویرایش نیست.
2. **قالب گزارش** ← `ExportTemplate` با فهرست ۲۷ عنصر، واحد و حد؛ ترتیب از داده می‌آید نه از کد.
3. **فایل خروجی** ← ذخیره در مسیر خصوصی `MEDIA_ROOT/reports/<year>/<report_id>/v<n>.xlsx` + هش SHA-256.
4. **تفاوت مشتری/داخلی** ← دو profile با `columns` متفاوت؛ profile مشتری هیچ ستون QC/ردپا/نام پرسنل ندارد.
5. **مقدار ناموجود** ← سلول خالی با `None`؛ ممنوعیت صفر.
6. **بی‌نام‌سازی** ← `AnonymizationRule` روی فیلدهای آزاد (یادداشت، نام آورنده) برای خروجی مشتری.

## Phase 1 — طراحی

- **مدل‌ها**: `ResultSet`, `ResultVersion`, `ReportVersion`, `ExportTemplate`, `AnonymizationRule`
- **سرویس‌ها**: `review.py` (تغییر با دلیل)، `exporter.py` (ساخت XLSX از قالب)، `anonymize.py`
- **API**:
  - `GET /api/results/{id}` · `POST /api/results/{id}/versions` (دلیل اجباری)
  - `POST /api/reports` (نوع مشتری/داخلی) · `GET /api/reports/{id}/download`
- **تست‌ها** (`backend/tests/reporting/`): `test_xlsx_layout.py` (A14)، `test_result_versioning.py` (A19)، `test_anonymization.py` (A25)، `test_report_immutability.py` (A31)

## Project Structure

```text
backend/apps/reporting/{models.py,services/,api/,templates/}
backend/tests/reporting/
```

## Risks

| ریسک | کاهش |
|---|---|
| ورود نتیجهٔ تأییدنشده به گزارش | فیلتر وضعیت + تست |
| تغییر فایل منتشرشده | ذخیرهٔ فایل تغییرناپذیر با هش + مسیر read-only |
| نشت نام شخص | تست A25 روی خروجی تولیدشده |
| عدم تطابق قالب با انتظار آزمایشگاه | تأیید قالب توسط مسئول فنی پیش از تحویل |

## Done When

- A14/A19/A25/A31 پاس با دادهٔ ساختگی
- خروجی مشتری فاقد QC و نام پرسنل
- گزارش منتشرشده پس از تغییر قواعد بایت‌به‌بایت ثابت
