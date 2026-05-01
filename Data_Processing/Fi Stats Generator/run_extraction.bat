@echo off
echo Starting extraction process...
python --version
if errorlevel 1 (
    echo Python not found, trying py command...
    py -3 --version
)

echo.
echo Downloading pyinstxtractor...
py -3 -c "import urllib.request; urllib.request.urlretrieve('https://raw.githubusercontent.com/extremecoders-re/pyinstxtractor/master/pyinstxtractor.py', 'pyinstxtractor.py')"

echo.
echo Running pyinstxtractor...
py -3 pyinstxtractor.py Fi_stats.exe

echo.
echo Listing extracted files...
dir /s /b Fi_stats.exe_extracted

echo.
echo Extraction complete!
pause
