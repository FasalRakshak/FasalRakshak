@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe -m pytest backend\tests -q || exit /b 1
call scripts\build.bat || exit /b 1
.venv\Scripts\python.exe -m scripts.browser_check

