@echo off
REM Windows batch script to set up environment and run tests
REM This script creates a virtual environment, installs dependencies, and runs pytest

echo ================================================
echo Security Hardening Demo - Test Runner
echo ================================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8 or higher from https://www.python.org/
    pause
    exit /b 1
)

echo [1/4] Checking for virtual environment...
if not exist "venv\" (
    echo Virtual environment not found. Creating new virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment
        pause
        exit /b 1
    )
    echo Virtual environment created successfully.
) else (
    echo Virtual environment already exists.
)

echo.
echo [2/4] Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo ERROR: Failed to activate virtual environment
    pause
    exit /b 1
)

echo.
echo [3/4] Installing dependencies...
pip install -q -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)
echo Dependencies installed successfully.

echo.
echo [4/4] Running test suite...
echo ================================================
echo.

REM Run pytest with verbose output and show print statements
pytest tests/ -v -s --tb=short

echo.
echo ================================================
echo Test execution completed.
echo.
echo To run tests again, use: pytest tests/ -v
echo To run specific tests, use: pytest tests/test_payment_service.py -v
echo To deactivate virtual environment, use: deactivate
echo ================================================
echo.

pause
