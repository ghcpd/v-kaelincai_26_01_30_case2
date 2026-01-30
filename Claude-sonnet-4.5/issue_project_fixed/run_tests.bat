@echo off
REM Test runner script for Windows

echo Running payment service security tests...
echo.

REM Run all tests with verbose output
pytest tests/ -v --cov=src --cov-report=term-missing

echo.
echo Test run complete.
pause
