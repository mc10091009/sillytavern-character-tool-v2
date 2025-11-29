@echo off
title SillyTavern Character Tool
cls

echo ============================================================
echo    SillyTavern Character Tool
echo ============================================================
echo.

REM Install dependencies if needed
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

call venv\Scripts\activate.bat 2>nul
pip install -q -r requirements.txt 2>nul

REM Create session directory
if not exist "flask_session" mkdir flask_session 2>nul

echo Server starting...
echo Open browser: http://localhost:5000
echo Press Ctrl+C to stop
echo ============================================================
echo.

python app.py
pause
