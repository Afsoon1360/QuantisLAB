@echo off
chcp 65001 >nul
setlocal EnableExtensions
title QuantisLAB Menu

set "ROOT=%~dp0"
set "BACKEND=%ROOT%backend"
set "FRONTEND=%ROOT%frontend"
set "PY=%BACKEND%\.venv\Scripts\python.exe"
set "ENV_FILE=C:\QuantisLAB_Runtime\secrets\backend.env"
set "BACKUP_DIR=C:\QuantisLAB_Runtime\backups"
set "PG_DUMP=C:\Program Files\PostgreSQL\17\bin\pg_dump.exe"

:menu
cls
echo ==========================================
echo            QuantisLAB  -  RUN
echo ==========================================
echo.
echo   1. اجرای مایگریشن ها (migrate)
echo   2. اجرای بک اند و فرانت اند
echo   3. توقف بک اند و فرانت اند
echo   4. ریستارت بک اند و فرانت اند
echo   5. بکاپ گرفتن از دیتابیس
echo   0. خروج
echo.
set "CHOICE="
set /p "CHOICE=شماره را وارد کنید: "
if "%CHOICE%"=="1" goto migrate
if "%CHOICE%"=="2" goto start_all
if "%CHOICE%"=="3" goto stop_all
if "%CHOICE%"=="4" goto restart_all
if "%CHOICE%"=="5" goto backup
if "%CHOICE%"=="0" exit /b 0
echo.
echo گزینه نامعتبر است.
pause
goto menu

:migrate
echo.
echo === اجرای مایگریشن ها ===
if not exist "%PY%" (
    echo پایتون پروژه پیدا نشد: %PY%
    pause
    goto menu
)
pushd "%BACKEND%"
"%PY%" manage.py migrate
set "RC=%ERRORLEVEL%"
popd
echo.
if "%RC%"=="0" (echo مایگریشن ها با موفقیت اجرا شدند.) else (echo خطا در اجرای مایگریشن ها. کد: %RC%)
pause
goto menu

:start_all
echo.
echo === اجرای بک اند و فرانت اند ===
if not exist "%PY%" (
    echo پایتون پروژه پیدا نشد: %PY%
    pause
    goto menu
)
call :port_busy 8000
if errorlevel 1 (
    echo بک اند از قبل روی پورت 8000 اجرا است.
) else (
    start "QuantisLAB Backend" cmd /k "cd /d %BACKEND% && %PY% manage.py runserver 127.0.0.1:8000"
    echo بک اند اجرا شد: http://127.0.0.1:8000
)
call :port_busy 5173
if errorlevel 1 (
    echo فرانت اند از قبل روی پورت 5173 اجرا است.
) else (
    start "QuantisLAB Frontend" cmd /k "cd /d %FRONTEND% && npm run dev"
    echo فرانت اند اجرا شد: http://127.0.0.1:5173
)
echo.
echo صبر کنید تا سرویس ها آماده شوند.
pause
goto menu

:stop_all
echo.
echo === توقف بک اند و فرانت اند ===
call :kill_ports
echo.
pause
goto menu

:restart_all
echo.
echo === ریستارت بک اند و فرانت اند ===
call :kill_ports
"%SystemRoot%\System32\timeout.exe" /t 2 /nobreak >nul
goto start_all

:backup
echo.
echo === بکاپ گرفتن از دیتابیس ===
if not exist "%ENV_FILE%" (
    echo فایل تنظیمات پیدا نشد: %ENV_FILE%
    pause
    goto menu
)
if not exist "%PG_DUMP%" (
    echo pg_dump پیدا نشد: %PG_DUMP%
    pause
    goto menu
)
if not exist "%BACKUP_DIR%" mkdir "%BACKUP_DIR%"

set "DB_NAME="
set "DB_USER="
set "DB_PASSWORD="
set "DB_HOST="
set "DB_PORT="
for /f "usebackq tokens=1,* delims==" %%A in ("%ENV_FILE%") do (
    if /i "%%A"=="DB_NAME" set "DB_NAME=%%B"
    if /i "%%A"=="DB_USER" set "DB_USER=%%B"
    if /i "%%A"=="DB_PASSWORD" set "DB_PASSWORD=%%B"
    if /i "%%A"=="DB_HOST" set "DB_HOST=%%B"
    if /i "%%A"=="DB_PORT" set "DB_PORT=%%B"
)
if "%DB_NAME%"=="" (
    echo DB_NAME در فایل تنظیمات پیدا نشد.
    pause
    goto menu
)
if "%DB_USER%"=="" (
    echo DB_USER در فایل تنظیمات پیدا نشد.
    pause
    goto menu
)
if "%DB_PASSWORD%"=="" (
    echo DB_PASSWORD در فایل تنظیمات پیدا نشد.
    pause
    goto menu
)
if "%DB_HOST%"=="" set "DB_HOST=127.0.0.1"
if "%DB_PORT%"=="" set "DB_PORT=5432"

for /f "usebackq delims=" %%T in (`powershell -NoProfile -Command "Get-Date -Format yyyyMMdd-HHmmss"`) do set "STAMP=%%T"
set "DUMP_FILE=%BACKUP_DIR%\quantislab-db-%STAMP%.dump"

set "PGPASSWORD=%DB_PASSWORD%"
"%PG_DUMP%" -Fc --no-owner --no-privileges -h "%DB_HOST%" -p "%DB_PORT%" -U "%DB_USER%" -f "%DUMP_FILE%" "%DB_NAME%"
set "RC=%ERRORLEVEL%"
set "PGPASSWORD="

echo.
if "%RC%"=="0" (
    echo بکاپ با موفقیت ساخته شد:
    echo %DUMP_FILE%
) else (
    echo خطا در گرفتن بکاپ. کد: %RC%
    if exist "%DUMP_FILE%" del /q "%DUMP_FILE%"
)
pause
goto menu

:port_busy
powershell -NoProfile -Command "if (Get-NetTCPConnection -LocalPort %1 -State Listen -ErrorAction SilentlyContinue) { exit 1 } else { exit 0 }"
exit /b %ERRORLEVEL%

:kill_ports
powershell -NoProfile -Command "$p = Get-NetTCPConnection -LocalPort 8000,5173 -State Listen -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique; if ($p) { $failed = @(); $p | ForEach-Object { try { Stop-Process -Id $_ -Force -ErrorAction Stop } catch { $failed += $_ } }; if ($failed.Count -gt 0) { Write-Output ('توقف این پردازه ها ممکن نشد (دسترسی رد شد): ' + ($failed -join ', ')) } else { Write-Output 'سرویس ها متوقف شدند.' } } else { Write-Output 'سرویسی در حال اجرا نبود.' }"
exit /b 0
