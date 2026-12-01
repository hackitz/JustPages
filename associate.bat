@echo off
REM Register JustPages as a PDF handler (per-user, no admin needed).
REM Double-click this on Windows. Re-run it after building JustPages.exe.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0associate.ps1"
pause
