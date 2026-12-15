@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run FIRST_RUN.bat before connecting air stations.
 pause
 exit /b 1
)
.venv\Scripts\python.exe -m scripts.station_keys
if errorlevel 1 pause
