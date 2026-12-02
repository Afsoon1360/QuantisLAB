# تمرین بازیابی (A22)

**وضعیت**: اجرا نشده — نیازمند بکاپ واقعی روی دیسک جدا، اجازهٔ ساخت دیتابیس تمرینی و تأیید مالک/مدیر سرور.
هدف این سند ثبت رویه و «مدرک واقعی» است؛ بدون اجرا، A22 پاس نیست.

## رویه

1. بکاپ شبانه:
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File ops\scripts\backup.ps1 `
     -BackupRoot E:\QuantisLAB-Backups `
     -EnvFile C:\QuantisLAB_Runtime\secrets\backend.env `
     -PrivateRoot C:\QuantisLAB_Runtime\private-files
   ```
2. بازبینی بکاپ (پیش از هر بازیابی اجباری است):
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File ops\scripts\verify-backup.ps1 `
     -BackupPath E:\QuantisLAB-Backups\quantislab-<stamp>
   ```
3. بازیابی روی دیتابیس و پوشهٔ جدا (هرگز روی دیتابیس زنده بدون `-AllowLive`):
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File ops\scripts\restore.ps1 `
     -BackupPath E:\QuantisLAB-Backups\quantislab-<stamp> `
     -TargetDb quantislab_drill `
     -TargetPrivateRoot D:\drill\private-files `
     -EnvFile C:\QuantisLAB_Runtime\secrets\backend.env `
     -ConfirmDrill
   ```
4. مقایسهٔ شمارش و هش فایل‌ها:
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File ops\scripts\compare-restore.ps1 `
     -RestoredDb quantislab_drill `
     -BackupPath E:\QuantisLAB-Backups\quantislab-<stamp> `
     -TargetPrivateRoot D:\drill\private-files `
     -EnvFile C:\QuantisLAB_Runtime\secrets\backend.env
   ```
5. باز کردن یک فایل خام قدیمی از نسخهٔ بازیابی‌شده و مقایسهٔ SHA-256 آن با رکورد `imports_uploadedfile.sha256`.
6. ثبت نتیجه و امضا در جدول زیر؛ سپس دیتابیس تمرینی حذف شود.

## ثبت نتیجه

| تاریخ | بکاپ | دیتابیس تمرینی | شمارش‌ها | هش فایل‌ها | نتیجه | امضا |
|---|---|---|---|---|---|---|
| — | — | — | — | — | **اجرا نشده** | — |

## نکات ایمنی اسکریپت‌ها

- `restore.ps1` بدون `-ConfirmDrill` اجرا نمی‌شود و اگر `TargetDb` برابر `DB_NAME` زنده باشد بدون `-AllowLive` متوقف می‌شود.
- هر سه اسکریپت، `backend.env` را فقط می‌خوانند و هیچ رازی را در خروجی چاپ نمی‌کنند.
- `backup.ps1` اگر مقصد و مبدأ روی یک درایو باشند متوقف می‌شود و بکاپ نیمه‌کاره را پاک می‌کند.
