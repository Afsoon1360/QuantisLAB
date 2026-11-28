@echo off
cd /d C:\QuantisLAB
where freebuff >nul 2>&1
if errorlevel 1 (
 echo Freebuff is not on PATH. Reopen CMD or inspect npm global prefix.
 pause
 exit /b 1
)
freebuff
