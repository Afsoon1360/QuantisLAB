# Implementation Plan: سخت‌سازی پیاده‌سازی برش نخست

**Branch**: `000-foundation-hardening` | **Spec**: `specs/000-foundation-hardening/spec.md`

## Summary

پنج نقص واقعی در پیاده‌سازی 001 برطرف می‌شود: قید یکتایی معیوب در PostgreSQL، شمارش ناقص پیش‌نمایش، نبود آزمون دسترسی ناشناس، نبود حسابرسی، و اتصال اپ به settings/urls که به‌دلیل ACL مسدود است.

## Technical Context

- Python 3.13 / Django 5.2 / DRF؛ اپ موجود `backend/apps/imports`
- آزمون: `pytest` با `config/settings_offline.py` (SQLite در حافظه)
- PostgreSQL 17 برای تأیید نهایی: **BLOCKED** (راز ناخوانا)
- بدون وابستگی جدید

## Constitution Check

| اصل | وضعیت | توضیح |
|---|---|---|
| ۲ (جریان اولیهٔ ورود و ردیابی) | PASS | یکتایی provenance تضمین می‌شود |
| ۳ (تغییرناپذیری و provenance) | PASS | قید اصلاح‌شده روی ستون‌های همیشه‌پر |
| ۴ (بدون حدس) | PASS | بدون تغییر منطق علمی |
| ۸ (آزمون صریح) | PASS | هر مورد تست اختصاصی دارد |
| ۱۰ (default deny، بدون افشا) | PASS | آزمون ۴۰۱ + حسابرسی |

## Phase 0 — تصمیم‌های طراحی

1. **قید جدید** ← `UniqueConstraint(fields=("reading", "source_sheet", "source_cell"), name="uniq_value_per_source_cell")`؛ حذف `element`, `wavelength_nm`, `unit` از قید چون `wavelength_nm` می‌تواند NULL باشد.
2. **شمارش** ← دو کوئری `values("value_state").annotate(n=Count("id"))` و `values("element").annotate(...)` روی `MeasuredValue.objects.filter(reading__source_file=...)`.
3. **صفحه‌بندی** ← `django.core.paginator.Paginator` روی `readings.select_related("source_file").prefetch_related("values")` با `page_size` پیش‌فرض ۱۰۰ و سقف ۵۰۰؛ `prefetch` کل فایل حذف می‌شود.
4. **حسابرسی** ← مدل `AuditEvent` با `actor` (SET_NULL)، `action`, `source_file` (SET_NULL)، `file_sha256`, `details`, `created_at`؛ ثبت در ویو، بدون هیچ endpoint ویرایش/حذف.
5. **دسترسی** ← `IsAuthenticated` موجود حفظ می‌شود؛ آزمون برای هر دو مسیر نوشته می‌شود.

## Phase 1 — طراحی

- **مدل‌ها** (`backend/apps/imports/models.py`): تغییر `Meta.constraints` در `MeasuredValue`؛ افزودن `AuditEvent`
- **ویوها** (`backend/apps/imports/api/views.py`): `_preview_query` با صفحه‌بندی؛ `_record_audit`
- **مهاجرت**: `0002_alter_measuredvalue_..._auditevent.py` (تولید با `makemigrations`)
- **تست‌ها**:
  - `backend/tests/imports/test_measured_value_constraint.py`
  - `backend/tests/imports/test_preview_pagination.py`
  - `backend/tests/imports/test_endpoints_require_auth.py`
  - `backend/tests/imports/test_audit_events.py`
- **قرارداد API**: به‌روزرسانی `specs/001-icp-oes-xlsx-import/contracts/imports-files-api.md` با `pagination`

## Project Structure

```text
backend/apps/imports/{models.py,api/views.py,migrations/0002_*.py}
backend/tests/imports/{test_measured_value_constraint,test_preview_pagination,test_endpoints_require_auth,test_audit_events}.py
specs/000-foundation-hardening/{spec,plan,tasks}.md
```

## Risks

| ریسک | کاهش |
|---|---|
| تغییر قید روی دیتابیسی با دادهٔ تکراری موجود | مهاجرت در محیط توسعه اجرا می‌شود؛ در تولید نیازمند بررسی پیش از migrate |
| صفحه‌بندی، قرارداد فعلی فرانت را بشکند | افزودن `pagination` و نگه‌داشتن `readings` (سازگاری عقب‌رو) |
| حسابرسی، حجم دیتابیس را رشد دهد | ایندکس روی `(action, created_at)` و مستندسازی چرخش/آرشیو |

## Done When

- قید جدید در SQLite آزموده شده و متن مهاجرت بازبینی شده
- شمارش/صفحه‌بندی با فایل ۶۰۰ قرائتی پاس
- هر دو endpoint برای ناشناس رد شوند
- حسابرسی برای آپلود و مشاهده ثبت شود
- وضعیت PostgreSQL و ACL با مدرک گزارش شده باشد
