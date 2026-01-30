@echo off
REM Windows batch script to set up environment and run tests for the fixed project

echo ================================================
echo Security Hardening - Fixed Project Test Runner
echo ================================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    pause
    exit /b 1
)

echo [1/4] Checking for virtual environment...
if not exist "venv\" (
    echo Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment
        pause
        exit /b 1
    )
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
pytest tests/ -v --cov=src --tb=short

set EXITCODE=%ERRORLEVEL%

echo.
echo ================================================
echo Test execution completed with exit code %EXITCODE%.
echo ================================================

deactivate >nul 2>&1

exit /b %EXITCODE%
