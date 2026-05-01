@echo off
cd /d "%~dp0"
echo Running CSV cleaning script...
python clean_csv.py
if errorlevel 1 (
    py clean_csv.py
)
pause
