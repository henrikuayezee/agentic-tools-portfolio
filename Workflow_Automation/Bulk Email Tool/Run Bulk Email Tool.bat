@echo off
REM Bulk Email Tool Launcher
REM This batch file launches the Bulk Email Tool application

title Bulk Email Tool Launcher

echo ========================================
echo    Bulk Email Tool Launcher
echo ========================================
echo.
echo Starting application...
echo.

REM Run the Python application
python bulk_email_app.py

REM If Python command fails, try py command (common on Windows)
if errorlevel 1 (
    echo.
    echo Python command failed, trying 'py' command...
    py bulk_email_app.py
)

REM If both fail, show error message
if errorlevel 1 (
    echo.
    echo ========================================
    echo ERROR: Could not launch the application
    echo ========================================
    echo.
    echo Possible issues:
    echo - Python is not installed
    echo - Python is not in your system PATH
    echo.
    echo Please make sure Python 3.7+ is installed
    echo Download from: https://www.python.org/downloads/
    echo.
    pause
)
