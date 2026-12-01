@echo off
REM Build a standalone JustPages.exe. Run this ON WINDOWS (double-click or .\build.bat).
REM Produces dist\JustPages.exe — a single file you can run without Python installed.
cd /d "%~dp0"
set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not exist "%PY%" set "PY=python"

echo Installing/upgrading PyInstaller...
"%PY%" -m pip install --upgrade pyinstaller
if errorlevel 1 goto :err

echo Building JustPages.exe (this takes a minute)...
"%PY%" -m PyInstaller --noconfirm --windowed --onefile --name JustPages ^
  --icon icon.ico --add-data "icon.ico;." --add-data "icon.png;." main.py
if errorlevel 1 goto :err

echo.
echo Success. Your app is at:  dist\JustPages.exe
pause
exit /b 0

:err
echo.
echo Build failed - see the messages above.
pause
exit /b 1
