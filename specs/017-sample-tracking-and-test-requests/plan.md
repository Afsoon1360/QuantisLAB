# Implementation Plan: پیگیری نمونه و درخواست آزمون

**Branch**: `017-sample-tracking-and-test-requests` | **Spec**: `specs/017-sample-tracking-and-test-requests/spec.md`
**Acceptance**: A17، A18، بند ۸.۳ (A21 و مجوز نقش‌ها در پلن ۰۰۷ آزموده می‌شود)

## Summary

درخواست آزمون، وضعیت نمونه با تاریخچه و نمای پرونده را اضافه می‌کند تا نمونه از پذیرش تا گزارش پیگیری شود.

## Technical Context

- اپ `backend/apps/samples/` (از ۰۰۷) توسعه می‌یابد
- PostgreSQL با `PROTECT` و رویداد تغییر وضعیت
- مجوز از ماتریس ۰۰۹ (پذیرش/کارشناس/مسئول فنی)
- بدون کتابخانهٔ جدید

## Constitution Check

| اصل | وضعیت | توضیح |
|---|---|---|
| ۳ (بدون حذف سابقه) | PASS | باطل‌سازی جای حذف |
| ۷ (رویداد تغییر) | PASS | هر گذار با کاربر/زمان/علت |
| ۴ (بدون تطبیق حدسی) | PASS | شناسهٔ نگاشت‌نشده برچسب صریح می‌گیرد |
| ۱۰ (دسترسی بسته) | PASS | جست‌وجو و ویرایش با مجوز |

## Phase 0 — تصمیم‌های طراحی

1. **درخواست آزمون** ← `TestRequest(sample, test_type, method_version?, requested_elements[], status)`.
2. **عناصر** ← آرایهٔ عناصر از فهرست روش؛ عنصر ناشناخته رد می‌شود.
3. **وضعیت** ← گذار مجاز در نقشهٔ ثابت (`accepted → queued → resulted → reviewed → reported`)؛ هر گذار رویداد.
4. **نمای پرونده** ← `aggregate` شمار وضعیت‌ها، بدون محاسبه در مرورگر.
5. **جست‌وجو** ← ایندکس روی `acceptance_code` و `raw_sample_id`؛ نگاشت‌نشده با پرچم.

## Phase 1 — طراحی

- **بک‌اند**: `apps/samples/models.py` (+`TestRequest`, `SampleStatusEvent`), `services/status.py`, `api/requests.py`, `api/search.py`
- **فرانت**: `pages/samples/SampleList.tsx`, `SampleDetail.tsx`, `SampleForm.tsx`, `CaseView.tsx`, `api/samples.ts`
- **تست‌ها**: `backend/tests/samples/test_test_requests.py`, `test_status_transitions.py`, `test_search.py`, `test_no_delete_with_history.py`

## Project Structure

```text
backend/apps/samples/{models.py,services/status.py,api/requests.py,api/search.py}
backend/tests/samples/
frontend/src/pages/samples/{SampleList.tsx,SampleDetail.tsx,SampleForm.tsx,CaseView.tsx}
frontend/src/api/samples.ts
```

## Risks

| ریسک | کاهش |
|---|---|
| وضعیت‌های متناقض با فایل‌های قدیمی | نقشهٔ گذار ثابت + رویداد + تست |
| جست‌وجوی کند | ایندکس دیتابیس + صفحه‌بندی |
| حذف نمونه با سابقه | `PROTECT` + تست منفی |

## Done When

- هر نمونه درخواست آزمون با عناصر معتبر داشته باشد
- هر تغییر وضعیت رویداد داشته باشد و گذار نامجاز رد شود
- جست‌وجو و نمای پرونده با دادهٔ ساختگی کار کند
