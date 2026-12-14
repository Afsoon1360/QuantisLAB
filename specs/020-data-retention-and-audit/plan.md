# Implementation Plan: نگهداری داده و حسابرسی

**Branch**: `020-data-retention-and-audit` | **Spec**: `specs/020-data-retention-and-audit/spec.md`
**Acceptance**: A25 (حریم خصوصی) — A22 و بکاپ در پلن 008

## Summary

سیاست نگهداری، فهرست واجد حذف، حذف قانونی با تأیید دوم، لاگ چرخشی و خروجی حسابرسی را می‌سازد.

## Technical Context

- اپ جدید `backend/apps/audit/` برای سیاست، درخواست حذف و خروجی حسابرسی
- دستور مدیریتی `manage.py retention_report` و `manage.py redact_record --confirm --requested-by <user> --approved-by <user>` (اجرای دستی، نه خودکار؛ دو کاربر متفاوت اجباری)
- تنظیم `LOGGING` با `RotatingFileHandler` در `config/settings.py`
- بدون کتابخانهٔ جدید

## Constitution Check

| اصل | وضعیت | توضیح |
|---|---|---|
| ۳ (داده علمی تغییرناپذیر) | PASS | حذف هویتی، داده علمی را نمی‌زند |
| ۷ (رویداد تغییر) | PASS | هر حذف با دلیل و تأیید دوم |
| ۱۰ (حریم خصوصی) | PASS | راز/داده حساس از لاگ بیرون |
| ۸ (آزمون صریح) | PASS | تست حذف/حفظ/لاگ |

## Phase 0 — تصمیم‌های طراحی

1. **سیاست** ← `RetentionPolicy(data_kind, days, basis, approved_by)` با پیش‌فرض «تعریف‌نشده».
2. **فهرست واجد حذف** ← دستور مدیریتی فقط‌خواندنی با خروجی جدول؛ بدون تغییر داده.
3. **حذف** ← `RedactionRequest` با دو مرحله (درخواست/تأیید)؛ فیلدهای هویتی خالی می‌شوند، رکورد علمی می‌ماند.
4. **لاگ** ← `RotatingFileHandler` با اندازه/نسخهٔ مشخص؛ فیلتر برای حذف کد ملی/گذرواژه.
5. **خروجی** ← فایل CSV از `AuditEvent`/`AuthEvent` با بازه و فیلتر.

## Phase 1 — طراحی

- **بک‌اند**: `apps/audit/models.py`, `services/retention.py`, `management/commands/{retention_report.py,redact_record.py}`, `api/audit_export.py`
- **تنظیمات**: بخش `LOGGING` در `config/settings.py`
- **تست‌ها**: `backend/tests/audit/test_retention_report.py`, `test_redaction_keeps_results.py`, `test_log_no_sensitive.py`

## Project Structure

```text
backend/apps/audit/{models.py,services/retention.py,management/commands/,api/audit_export.py}
backend/tests/audit/
```

## Risks

| ریسک | کاهش |
|---|---|
| حذف خودکار ناخواسته | هیچ cron خودکار؛ دستور دستی + تأیید دوم |
| حذف داده علمی | تست صریح حفظ نتایج و رویداد |
| نشت داده حساس در لاگ | فیلتر + تست الگوهای کد ملی/گذرواژه |

## Done When

- فهرست واجد حذف بدون تغییر داده تولید شود
- حذف قانونی با تأیید دوم و حفظ سوابق علمی کار کند
- لاگ چرخشی و بدون داده حساس باشد
