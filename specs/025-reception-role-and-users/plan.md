# Implementation Plan: نقش پذیرش و مدیریت کاربران (025)

- `apps/accounts/roles.py`: نقش `reception` و قابلیت‌های `samples.view`/`samples.receive`/`samples.device_list`؛ به‌روزرسانی ماتریس.
- مهاجرت `accounts.0003_seed_reception_role` برای گروه ثابت reception.
- `apps/accounts/permissions.py`: `CanUseSamples` و `CanUseDeviceList`.
- مسیرهای `apps/samples/api/`: جایگزینی `CanUseImports` با `CanUseSamples`/`CanUseDeviceList`؛ تأییدها همچنان `CanApproveVersion`.
- فرانت: `api/accounts.ts`، `pages/accounts/UsersPage.tsx`، مسیر `/accounts`، منو و محافظ مسیرهای نمونه بر پایه `samples.view`، و هدایت خانه برای نقش پذیرش.
- تست: `backend/tests/accounts/test_reception_role.py` و به‌روزرسانی تست ماتریس قابلیت.
