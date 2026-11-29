@echo off
title Employee Payroll System - Apex Portal
echo ========================================================
echo   STARTING EMPLOYEE PAYROLL SYSTEM (FLASK + SQLITE)
echo ========================================================
echo.

if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
    "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" app.py
) else (
    python app.py
)

pause
