# Operations boundary

> **لاگ و حسابرسی**: هیچ ادعای «غیرقابل‌دستکاری مطلق» در این سامانه نمی‌شود. لاگ با `RotatingFileHandler` چرخش می‌کند و خروجی حسابرسی از رویدادهای append-only استخراج می‌شود؛ زنجیرهٔ هش لاگ اختیاری است و اگر فعال نباشد، صریح اعلام می‌شود. رویهٔ بکاپ/چرخش دیسک در پلن ۰۰۸ مستند شده است.
**بستهٔ دادهٔ آزمون (۰۲۲):** مسیر بسته بیرون مخزن است: `C:\QuantisLAB_Runtime\golden-dataset`. هیچ فایل واقعی داخل مخزن یا در سرویس ابری قرار نمی‌گیرد. بازرسی بسته با `manage.py verify_dataset --path <dir> --names <real-names.txt> --write-manifest <MANIFEST.md>` انجام می‌شود؛ هر یافتهٔ هویتی دستور را با خطا متوقف می‌کند. فایل نام‌های واقعی هم بیرون مخزن می‌ماند.

Bootstrap is DEV-only and does not publish a web service. Before intranet use: choose a dedicated least-privilege Windows service account, TLS with internal CA, tested backup+restore to separate storage, restricted firewall/VLAN, upload limits, audit collection and patch plan. No firewall rule or public access is created by this bootstrap.
