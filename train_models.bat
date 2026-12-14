@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe -m ml.train || exit /b 1
.venv\Scripts\python.exe -m ml.train --evaluate
