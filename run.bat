@echo off
title Employee Payroll System
cd /d "%~dp0"

rem Find Python: the default per-user install, then the py launcher, then python on PATH
set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if exist "%PY%" goto found
set "PY=py"
where py >nul 2>nul && goto found
set "PY=python"

:found
rem Install Flask and the other packages the first time
"%PY%" -c "import flask" >nul 2>nul || "%PY%" -m pip install -r requirements.txt

"%PY%" app.py
pause
