@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3.11 -m venv .venv
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -m pip install -r backend\requirements.txt || exit /b 1
call scripts\build.bat install || exit /b 1
if not exist ml\models\crop.joblib call train_models.bat
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -c "import backend.main; backend.main.model(); print('Ready. Run start.bat')"
