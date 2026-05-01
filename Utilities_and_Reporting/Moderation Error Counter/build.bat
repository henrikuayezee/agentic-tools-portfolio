@echo off
echo ============================================
echo  Moderation Counter - Build Script
echo ============================================
echo.

echo [1/2] Installing dependencies...
pip install pyperclip pyinstaller

echo.
echo [2/2] Building .exe (this may take ~30 seconds)...
pyinstaller --onefile --windowed --name "ModerationCounter" moderation_counter.py

echo.
echo ============================================
echo  Done!  Your .exe is in the  dist\  folder.
echo ============================================
pause
