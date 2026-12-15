@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run FIRST_RUN.bat first, stop the local server, then run this file.
 pause
 exit /b 1
)
.venv\Scripts\python.exe -c "import psycopg, win32crypt, certifi" >nul 2>&1
if errorlevel 1 (
 .venv\Scripts\python.exe -m pip install --only-binary=:all: -r backend\runtime.txt
 if errorlevel 1 goto failed
)
.venv\Scripts\python.exe -m scripts.connect_supabase
if errorlevel 1 goto failed
pause
exit /b 0
:failed
echo Setup did not complete. Your SQLite data is unchanged.
pause
exit /b 1
