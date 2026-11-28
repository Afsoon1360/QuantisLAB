# Implementation Plan: بهره‌برداری آفلاین و بازیابی

**Branch**: `008-offline-ops-restore` | **Spec**: `specs/008-offline-ops-restore/spec.md`
**Roadmap**: OPS | **Acceptance**: A20, A22

## Summary

آماده‌سازی سرور ویندوز بدون اینترنت عمومی، با رازهای بیرون مخزن، سرویس کم‌دسترسی، بکاپ روی محل جدا و تمرین بازیابی مستند. این برش نیازمند دسترسی مدیر سرور و تأیید مالک است.

## Technical Context

- Windows Server (نسخهٔ نهایی: تصمیم مالک)، Python 3.13، PostgreSQL 17، Node build یک‌باره روی ماشین build
- اجرای سرویس: NSSM یا Scheduled Task (تصمیم در plan نهایی)، حساب سرویس بدون دسترسی Administrator
- Reverse proxy/HTTPS: نیازمند برنامهٔ بازبینی‌شدهٔ جدا (خارج از دامنهٔ این برش)
- بکاپ: `pg_dump` + کپی فایل‌های خام/گزارش با چک‌سام

## Constitution Check

| اصل | وضعیت | توضیح |
|---|---|---|
| ۱۰ (راز بیرون مخزن، بدون افشا) | PASS | `C:\QuantisLAB_Runtime\secrets` با ACL محدود |
| ۱۱ (deploy نیازمند plan بازبینی‌شده) | PASS | همین سند نقش آن plan را دارد و نیازمند تأیید است |
| ۸ (شواهد واقعی) | PASS | A20/A22 فقط با سند اجراشده پاس می‌شوند |
| ۱ (بدون بازتفسیر سند) | PASS | انحراف‌ها (مثل listen روی 0.0.0.0) ثبت می‌شوند |

## Phase 0 — تصمیم‌های طراحی

1. **پیکربندی** ← همهٔ متغیرها از `backend.env` بیرون مخزن؛ نبود فایل → خطای صریح در startup.
2. **دارایی فرانت** ← build یک‌باره در محیط build و کپی خروجی به سرور؛ بدون npm install روی سرور.
3. **فونت/استایل محلی** ← حذف هر منبع CDN؛ بررسی با جست‌وجوی `http` در خروجی build.
4. **ACL** ← مجوز خواندن فقط برای حساب سرویس و گروه مدیران؛ ساختار پیشنهادی در `docs/BOOTSTRAP_AUDIT_FA.md` (§8.1).
5. **بکاپ** ← `pg_dump -Fc` + `robocopy` فایل‌ها به مسیر جدا + فایل manifest با SHA-256؛ نگهداری N نسخه.
6. **بازیابی** ← رویهٔ گام‌به‌گام با معیار پذیرش: شمارش رکوردها و تطابق هش فایل خام.
7. **پایش** ← لاگ چرخشی و بررسی فضای دیسک؛ بدون ارسال به سرویس ابری.

## Phase 1 — طراحی

- **اسکریپت‌ها** (`ops/scripts/`): `backup.ps1`, `restore.ps1`, `verify-backup.ps1`, `install-service.ps1`
- **اسناد** (`ops/`): `DEPLOY_WINDOWS.md`, `BACKUP_RESTORE.md`, `OFFLINE_CHECKLIST.md` (A20)، `RESTORE_DRILL.md` (A22)
- **معیار پذیرش**: چرخهٔ کامل روی ماشین بدون اینترنت + تمرین بازیابی با امضا

## Project Structure

```text
ops/
├── scripts/{backup.ps1,restore.ps1,verify-backup.ps1,install-service.ps1}
└── {DEPLOY_WINDOWS.md,BACKUP_RESTORE.md,OFFLINE_CHECKLIST.md,RESTORE_DRILL.md}
```

## Risks

| ریسک | کاهش |
|---|---|
| اجرای سرویس با Administrator | اسکریپت نصب با حساب اختصاصی + بازرسی |
| بازبودن پورت روی شبکهٔ عمومی | bind به loopback + بررسی netstat |
| بکاپ بدون آزمون بازیابی | تمرین اجباری A22 |
| نشت راز در لاگ | فیلتر لاگ + بازبینی |

## Done When

- A20 و A22 با مدرک اجراشده (نه ادعا) ثبت شوند
- هیچ راز/فایل محیطی در مخزن نباشد
- رویهٔ بازیابی توسط مالک تأیید شود
