# Implementation Plan: فیلدهای فرم پذیرش (024)

مدل `Sample` را با فیلدهای بند ۴.۱ کامل می‌کند، اعتبارسنجی «نام + یک راه تماس» را در سرویس می‌گذارد، فیلدهای هویتی را در پاسخ API محدود می‌کند و فرم فرانت را کامل می‌کند.

- بک‌اند: `apps/samples/models.py`، `services/reception.py`، `api/serializers.py`، `api/views.py`؛ `apps/audit/services/retention.py` (پاک‌سازی قانونی).
- فرانت: `frontend/src/api/samples.ts`، `pages/samples/SampleForm.tsx`.
- تست: `backend/tests/samples/test_reception_fields.py` و به‌روزرسانی fixtureهای موجود پذیرش با آورندهٔ ساختگی.
- مهاجرت تازه برای فیلدهای `Sample`؛ بدون تغییر داده.
