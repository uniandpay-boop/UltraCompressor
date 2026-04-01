@echo off
title UltraCompressor v3.0
cd /d "%~dp0"

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found. Run install.bat first.
    pause
    exit /b 1
)

python -c "import PyQt6" >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] PyQt6 not installed.
    echo Running install.bat...
    call install.bat
)

python main.py %*

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Program exited with error. Check ultracompressor.log
    pause
)
