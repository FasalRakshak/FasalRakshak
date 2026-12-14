@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto install
echo Creating a local Python 3.11 environment...
py -3.11 -m venv .venv
if exist ".venv\Scripts\python.exe" goto install
python -c "import sys; assert sys.version_info[:2]==(3,11) and sys.maxsize>2**32" || goto missing
python -m venv .venv || goto failed
:install
echo Installing required packages. Keep this window open.
.venv\Scripts\python.exe -m pip install --only-binary=:all: -r backend\runtime.txt || goto failed
.venv\Scripts\python.exe -c "from backend.main import model; model(); print('Model loaded. Starting FasalRakshak...')" || goto failed
call start.bat
exit /b
:missing
echo Install Python 3.11 64-bit with the Python launcher, then try again.
pause
exit /b 1
:failed
echo Setup failed. Check the internet connection, Python version and errors above.
pause
exit /b 1
