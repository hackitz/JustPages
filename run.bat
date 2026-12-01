@echo off
REM Launch JustPages. Double-click this file, or run .\run.bat [optional.pdf]
cd /d "%~dp0"
set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if exist "%PY%" (
    "%PY%" main.py %*
) else (
    python main.py %*
)
if errorlevel 1 pause
