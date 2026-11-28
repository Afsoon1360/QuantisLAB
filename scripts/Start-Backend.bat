@echo off
cd /d C:\QuantisLAB\backend
if not exist .venv\Scripts\python.exe (echo Run Setup-QuantisLAB.bat first & exit /b 1)
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
