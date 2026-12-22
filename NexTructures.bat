@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"
title Nextructures 2027 V7.0 - Open-Source Structural Steel and Concrete BIM Platform

echo ============================================================
echo   Nextructures 2027 V7.0
echo   Free Open-Source 3D Structural Steel and Concrete Platform
echo ============================================================
echo.

set "PYTHON_EXE="

REM 1. Prefer local project virtual environment
if exist ".venv\Scripts\python.exe" (
    set "PYTHON_EXE=.venv\Scripts\python.exe"
) else if exist "venv\Scripts\python.exe" (
    set "PYTHON_EXE=venv\Scripts\python.exe"
)

REM 2. Prefer Python 3.12 / 3.11 / 3.13 (best wheel support for PySide6 and IfcOpenShell)
if not defined PYTHON_EXE (
    for %%V in (3.12 3.11 3.13) do (
        if not defined PYTHON_EXE (
            py -%%V -c "import sys" >nul 2>&1
            if !errorlevel! equ 0 set "PYTHON_EXE=py -%%V"
        )
    )
)

REM 3. Fallback to default py launcher or python in PATH
if not defined PYTHON_EXE (
    py -c "import sys" >nul 2>&1
    if !errorlevel! equ 0 (
        set "PYTHON_EXE=py"
    ) else (
        python -c "import sys" >nul 2>&1
        if !errorlevel! equ 0 set "PYTHON_EXE=python"
    )
)

if not defined PYTHON_EXE (
    echo [ERROR] Python was not found on this machine.
    echo Please install Python 3.12 from https://www.python.org/downloads/
    echo ^(check "Add Python to PATH" during installation^).
    echo.
    pause
    exit /b 1
)

echo [INFO] Using Python: %PYTHON_EXE%
%PYTHON_EXE% --version

REM 4. Check required GUI dependency (PySide6)
%PYTHON_EXE% -c "import PySide6, packaging" >nul 2>&1
if errorlevel 1 (
    echo.
    echo [MISSING] Required Python packages ^(e.g. PySide6^) are not installed in this environment.
    echo.
    choice /C YN /M "Install dependencies from requirements.txt now"
    if errorlevel 2 (
        echo.
        echo You can install manually later with:
        echo     %PYTHON_EXE% -m pip install -r requirements.txt
        echo.
        pause
        exit /b 1
    )
    echo.
    echo [INFO] Installing dependencies from requirements.txt...
    %PYTHON_EXE% -m pip install --upgrade pip
    %PYTHON_EXE% -m pip install -r requirements.txt
    if errorlevel 1 (
        echo.
        echo [ERROR] Package installation failed.
        echo Note: Python 3.12 is recommended if PySide6/IfcOpenShell wheels are
        echo not yet published for your Python version.
        echo.
        pause
        exit /b 1
    )
)

echo.
echo [INFO] Starting Nextructures 2027 V7.0...
%PYTHON_EXE% NexTructures.py
set "APP_EXIT=%errorlevel%"
if %APP_EXIT% neq 0 (
    echo.
    echo [ERROR] Nextructures exited with code %APP_EXIT%.
    pause
)
exit /b %APP_EXIT%
