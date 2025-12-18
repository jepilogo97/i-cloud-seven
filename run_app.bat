@echo off
echo ============================================================
echo Bank Term Deposit Prediction - Quick Start
echo ============================================================
echo.

echo [Step 1] Checking Python installation...
python --version
if errorlevel 1 (
    echo ERROR: Python not found! Please install Python 3.8+
    pause
    exit /b 1
)
echo OK: Python found!
echo.

echo [Step 2] Installing dependencies...
pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)
echo OK: Dependencies installed!
echo.

echo [Step 3] Training advanced model...
echo This may take 5-10 minutes...
python src\advanced_modeling.py
if errorlevel 1 (
    echo ERROR: Model training failed
    pause
    exit /b 1
)
echo OK: Model trained successfully!
echo.

echo [Step 4] Launching web application...
echo.
echo The app will open in your browser at http://localhost:8501
echo.
echo Press Ctrl+C to stop the server
echo.
python -m streamlit run src\app.py

pause
