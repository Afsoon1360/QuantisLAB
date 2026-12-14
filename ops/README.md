# Operations boundary

> **لاگ و حسابرسی**: هیچ ادعای «غیرقابل‌دستکاری مطلق» در این سامانه نمی‌شود. لاگ با `RotatingFileHandler` چرخش می‌کند و خروجی حسابرسی از رویدادهای append-only استخراج می‌شود؛ زنجیرهٔ هش لاگ اختیاری است و اگر فعال نباشد، صریح اعلام می‌شود. رویهٔ بکاپ/چرخش دیسک در پلن ۰۰۸ مستند شده است.
Bootstrap is DEV-only and does not publish a web service. Before intranet use: choose a dedicated least-privilege Windows service account, TLS with internal CA, tested backup+restore to separate storage, restricted firewall/VLAN, upload limits, audit collection and patch plan. No firewall rule or public access is created by this bootstrap.
