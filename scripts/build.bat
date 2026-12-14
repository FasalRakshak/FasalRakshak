@echo off
setlocal
cd /d "%~dp0..\frontend"
where pnpm.cmd >nul 2>&1
if errorlevel 1 (
 set "PATH=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin;%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\bin\fallback;%PATH%"
)
if "%1"=="install" call pnpm.cmd install --frozen-lockfile
if errorlevel 1 exit /b 1
call pnpm.cmd build
