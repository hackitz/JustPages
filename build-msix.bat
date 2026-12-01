@echo off
REM ============================================================================
REM  Build JustPages.msix for the Microsoft Store.
REM  Run this ON WINDOWS. Requires: Python + PyInstaller, and the Windows 10/11
REM  SDK (for makeappx.exe / signtool.exe).
REM
REM  FIRST: edit AppxManifest.xml and replace the three <<PLACEHOLDER>> values
REM  with your Partner Center identity (Name, Publisher, PublisherDisplayName).
REM ============================================================================
setlocal
cd /d "%~dp0"
set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not exist "%PY%" set "PY=python"

REM --- read the version from AppxManifest.xml so the .msix filename shows it ---
set "VER="
for /f "usebackq delims=" %%A in (`powershell -NoProfile -Command "[xml]$x=Get-Content -Raw 'AppxManifest.xml'; $x.Package.Identity.Version"`) do set "VER=%%A"
if not defined VER set "VER=0.0.0.0"
set "OUT=dist\JustPages_%VER%.msix"
echo Building JustPages version %VER%

echo [1/4] Building app (one-folder, required for MSIX)...
"%PY%" -m pip install --upgrade pyinstaller >nul 2>&1
"%PY%" -m PyInstaller --noconfirm --windowed --onedir --name JustPages ^
  --icon icon.ico main.py
if errorlevel 1 goto :err

echo [2/4] Staging manifest + assets into the package layout...
copy /Y AppxManifest.xml "dist\JustPages\AppxManifest.xml" >nul
if exist "dist\JustPages\Assets" rmdir /S /Q "dist\JustPages\Assets"
xcopy /E /I /Y Assets "dist\JustPages\Assets" >nul

echo [3/4] Locating makeappx.exe...
set "MAKEAPPX="
where makeappx.exe >nul 2>&1 && set "MAKEAPPX=makeappx.exe"
if not defined MAKEAPPX for /f "delims=" %%F in ('where /r "%ProgramFiles(x86)%\Windows Kits" makeappx.exe 2^>nul') do set "MAKEAPPX=%%F"
if not defined MAKEAPPX for /f "delims=" %%F in ('where /r "%ProgramFiles%\Windows Kits" makeappx.exe 2^>nul') do set "MAKEAPPX=%%F"
if not defined MAKEAPPX for /f "delims=" %%F in ('where /r "%ProgramFiles%\Microsoft Visual Studio" makeappx.exe 2^>nul') do set "MAKEAPPX=%%F"
if not defined MAKEAPPX for /f "delims=" %%F in ('where /r "%ProgramFiles(x86)%\Microsoft Visual Studio" makeappx.exe 2^>nul') do set "MAKEAPPX=%%F"
if "%MAKEAPPX%"=="" (
  echo.
  echo makeappx.exe not found - the Windows SDK isn't installed.
  echo Install it, then re-run this script:
  echo     winget install --id Microsoft.WindowsSDK.10.0.26100
  echo   ^(or:  winget search "Windows SDK"  to pick a version^)
  echo Alternatively run this script from a "Developer Command Prompt for VS".
  goto :err
)
echo Using makeappx: %MAKEAPPX%

echo [4/4] Packing %OUT% ...
"%MAKEAPPX%" pack /o /d "dist\JustPages" /p "%OUT%"
if errorlevel 1 goto :err

echo.
echo Done:  %OUT%
echo.
echo NEXT:
echo  - For the Store: upload %OUT% in Partner Center (the Store
echo    signs it for you - no certificate needed).
echo  - To TEST locally first, sign it with your own cert, e.g.:
echo      signtool sign /fd SHA256 /a /f MyTest.pfx /p PASSWORD "%OUT%"
echo    (the signing Publisher must match Identity Publisher in AppxManifest.xml),
echo    install that cert into "Trusted People", then double-click the .msix.
pause
exit /b 0

:err
echo.
echo Build failed - see the messages above.
pause
exit /b 1
