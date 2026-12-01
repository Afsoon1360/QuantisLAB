# Implementation Plan: پذیرش نمونه و شماره‌گذاری شمسی

**Branch**: `007-sample-reception-numbering` | **Spec**: `specs/007-sample-reception-numbering/spec.md`
**Roadmap**: فاز ۲ | **Acceptance**: A15, A16, A17, A18, A21

## Summary

پذیرش نمونه با شمارهٔ ماهانهٔ شمسی اتمیک، تفکیک منشأ داخلی/خارجی، اتصال نمونه به پروندهٔ پروژه و کنترل نقش‌ها. این ویژگی پس از بسته‌شدن فاز ۱ آغاز می‌شود؛ اکنون فقط طراحی است.

## Technical Context

- Django 5.2 + DRF؛ اپ `backend/apps/samples/`
- PostgreSQL 17 با `SELECT ... FOR UPDATE` روی ردیف شمارنده و `transaction.atomic`
- تبدیل تاریخ شمسی: کتابخانهٔ تست‌شده (نیازمند تأیید نسخه در plan نهایی)
- نقش‌ها: از ویژگی `009-accounts-and-roles` (`operator`, `technical_manager`, `admin`) — اینجا تعریف نمی‌شوند

## Constitution Check

| اصل | وضعیت | توضیح |
|---|---|---|
| ۳ (دادهٔ خام و provenance) | PASS | نمونه به فایل/قرائت‌های اصلی ارجاع می‌دهد |
| ۷ (نسخه‌دار/تغییرناپذیر) | PASS | شمارهٔ پذیرش تغییرناپذیر |
| ۸ (آزمون صریح) | PASS | A15–A18/A21 |
| ۹ (استک ثابت) | PASS | بدون سرویس جدید |
| ۱۰ (دسترسی پیش‌فرض بسته) | PASS | role-based، رد تلاش غیرمجاز با رویداد |

## Phase 0 — تصمیم‌های طراحی

1. **شمارنده** ← جدول `ReceptionCounter(year, month, last_value)` با قفل ردیف؛ صدور در یک تراکنش.
2. **قالب شماره** ← `YYYY-MM-NNNN` با ماه شمسی (`1405-09-0001`).
3. **بازنشانی ماه** ← ردیف جدید برای ماه جدید؛ بدون بازنویسی ردیف قبلی.
4. **تاریخ مرجع** ← تاریخ شمسی پذیرش ذخیره و در گزارش نمایش؛ محاسبهٔ تاریخ دستی ممنوع.
5. **منشأ** ← `internal` | `external` با فیلدهای آورنده برای خارجی.
6. **اتصال پروژه** ← `Sample.project` اجباری؛ نگاشت شناسه از ویژگی ۰۰۲.
7. **هم‌زمانی** ← تست با ۵۰ درخواست موازی و بررسی یکتایی.

## Phase 1 — طراحی

- **مدل‌ها**: `Sample`, `ReceptionCounter`, `Project`, `Case`
- **سرویس**: `reception.py` — `accept_sample(payload)` با تراکنش و قفل
- **API**: `POST /api/samples`, `GET /api/samples`, `PATCH /api/samples/{id}` (با مجوز)
- **تست‌ها** (`backend/tests/samples/`): `test_concurrent_sequence.py` (A15)، `test_jalali_rollover.py` (A16)، `test_origin_separation.py` (A17)، `test_multi_project.py` (A18)، `test_roles.py` (A21)

## Project Structure

```text
backend/apps/samples/{models.py,services/reception.py,api/}
backend/tests/samples/
```

## Risks

| ریسک | کاهش |
|---|---|
| شمارهٔ تکراری در هم‌زمانی | قفل ردیف + قید یکتایی + تست موازی |
| خطای تبدیل شمسی در مرز ماه/سال | تست مرزی A16 + کتابخانهٔ آزموده |
| ورود نقش‌های ناکافی | permission class + رویداد |

## Done When

- ۵۰ درخواست موازی بدون شمارهٔ تکراری
- مرز ماه/سال شمسی درست
- هیچ اتصال حدسی شناسه به پروژه
