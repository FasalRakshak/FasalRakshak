@echo off
setlocal
cd /d "%~dp0"
if not exist "data\raw\" mkdir "data\raw" || exit /b 1
if not exist "ml\models\crop.joblib" if not exist "data\raw\Crop_recommendation.csv" (
    echo Missing data\raw\Crop_recommendation.csv needed to train the crop model.
    echo Copy the four original CSVs listed in docs\DATASETS.md into data\raw and run setup.bat again.
    exit /b 1
)
if not exist ".venv\Scripts\python.exe" py -3.11 -m venv .venv
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -m pip install -r backend\requirements.txt || exit /b 1
call scripts\build.bat install || exit /b 1
if not exist ml\models\crop.joblib call train_models.bat
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -c "import backend.main; backend.main.model(); print('Ready. Run start.bat')"
