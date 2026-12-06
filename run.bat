@echo off
setlocal
cd /d "%~dp0"
echo ==========================================
echo   AI Resume Skill Extractor
echo ==========================================

if not exist "app.py" goto no_project
python --version >nul 2>&1
if errorlevel 1 goto no_python

if not exist ".venv\Scripts\activate.bat" (
    echo Creating the virtual environment...
    python -m venv .venv
    if errorlevel 1 goto failed
)
call ".venv\Scripts\activate.bat"

if not exist ".venv\installed.flag" (
    echo Installing packages - the first time takes a few minutes...
    python -m pip install -r requirements.txt
    if errorlevel 1 goto failed
    echo ok> ".venv\installed.flag"
)

if not exist "sample_files" python create_samples.py

if not exist "model\weights.npz" (
    echo Training the AI model - 1 minute, only the first time...
    python train_model.py
    if errorlevel 1 goto failed
)

echo.
echo Starting the app. Your browser will open soon.
echo Keep this window open while you use the app. Close it to stop.
echo.
python -m streamlit run app.py
goto end

:no_project
echo ERROR: app.py was not found next to run.bat.
echo If you opened run.bat from inside the zip file, extract the zip first.
goto end

:no_python
echo ERROR: Python was not found. Install Python 3.10 to 3.12 from python.org
echo and tick "Add Python to PATH" during installation.
goto end

:failed
echo.
echo SOMETHING FAILED. Copy the text above and send it for help.

:end
echo.
echo The app has stopped. Press any key to close this window.
pause >nul
