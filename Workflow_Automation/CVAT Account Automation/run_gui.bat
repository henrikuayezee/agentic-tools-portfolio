@echo off
REM CVAT Email Automation Tool - GUI Launcher
REM Double-click this file to launch the GUI application

echo Starting CVAT Email Automation Tool...
python gui.py

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Error: Failed to start the application.
    echo Make sure Python is installed and requirements are met.
    echo.
    pause
)
