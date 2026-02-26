@echo off
REM Mental Health Prediction System - Quick Start Script (Windows)
REM Run this script to initialize the system

setlocal enabledelayedexpansion

echo.
echo ======================================================================
echo MENTAL HEALTH PREDICTION - QUICK START (Windows)
echo ======================================================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found. Please install Python 3.10+
    pause
    exit /b 1
)

echo [1/6] Checking virtual environment...
if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)
call .venv\Scripts\activate.bat
echo Virtual environment activated

echo.
echo [2/6] Installing dependencies...
pip install -q -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo [3/6] Checking environment configuration...
if not exist ".env" (
    echo Creating .env file...
    (
        echo DJANGO_SECRET_KEY=dev-secret-key-change-in-production
        echo DJANGO_DEBUG=true
        echo MONGODB_URI=mongodb://localhost:27017/mental_health_db
        echo MONGODB_NAME=mental_health_db
    ) > .env
    echo Created .env - Update MONGODB_URI if needed
) else (
    echo .env already exists
)

echo.
echo [4/6] Running Django migrations...
python manage.py migrate --noinput
if errorlevel 1 (
    echo WARNING: Migration failed - MongoDB might not be running
    echo Please start MongoDB and run: python manage.py migrate
)

echo.
echo [5/6] Verifying model artifacts...
if not exist "artifacts\best_model.joblib" (
    echo WARNING: Model artifacts missing
    echo Run: python 02_model_training.py
) else (
    echo Model artifacts found
)

echo.
echo [6/6] Running tests...
python test_api_locally.py
if errorlevel 1 (
    echo Some tests failed - check logs above
) else (
    echo All tests passed!
)

echo.
echo ======================================================================
echo QUICK START COMPLETE
echo ======================================================================
echo.
echo To start the development server:
echo   python manage.py runserver
echo.
echo To run tests:
echo   python test_api_locally.py
echo.
echo To retrain models:
echo   python manage.py retrain_models --dataset mental_health_dataset.csv
echo.
echo For more help, see SETUP_GUIDE.md
echo.

pause
