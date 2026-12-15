@echo off
setlocal
cd /d "%~dp0"
echo Opening the separate SQLite workspace. Changes here do not sync to Supabase.
set "FASAL_DB=sqlite:///data/farms.db"
call start.bat
