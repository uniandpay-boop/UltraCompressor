@echo off
setlocal EnableDelayedExpansion
title UltraCompressor v3.0 - Installer

echo ============================================================
echo  UltraCompressor v3.0 - Installer
echo ============================================================
echo.

REM Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found.
    echo Please install Python 3.10+ from https://www.python.org/downloads/
    echo Make sure to check Add Python to PATH during installation.
    pause
    exit /b 1
)

for /f "tokens=2" %%v in ('python --version 2^>^&1') do set PY_VER=%%v
echo [OK] Python %PY_VER% detected

echo.
echo [STEP 1/3] Upgrading pip...
python -m pip install --upgrade pip --quiet
echo [OK] pip upgraded

echo.
echo [STEP 2/3] Installing packages (2-5 min)...
echo.
python -m pip install PyQt6>=6.4.0 zstandard>=0.21.0 lz4>=4.0.0 py7zr>=0.21.0 rarfile>=4.0 pycryptodome>=3.18.0 argon2-cffi>=21.3.0 reedsolo>=1.7.0 pyqtgraph>=0.13.0 psutil>=5.9.0 numpy>=1.24.0

if %errorlevel% neq 0 (
    echo [WARN] Bulk install failed. Trying one-by-one...
    python -m pip install PyQt6
    python -m pip install zstandard
    python -m pip install lz4
    python -m pip install py7zr
    python -m pip install rarfile
    python -m pip install pycryptodome
    python -m pip install argon2-cffi
    python -m pip install reedsolo
    python -m pip install pyqtgraph
    python -m pip install psutil
    python -m pip install numpy
)

echo.
echo [STEP 3/3] Verifying...
python -c "import PyQt6; print('[OK] PyQt6', PyQt6.QtCore.QT_VERSION_STR)"
python -c "import zstandard; print('[OK] zstandard', zstandard.__version__)"
python -c "import py7zr; print('[OK] py7zr')"
python -c "import Crypto; print('[OK] pycryptodome')" 2>nul || echo [WARN] pycryptodome fallback
python -c "import argon2; print('[OK] argon2-cffi')" 2>nul || echo [WARN] argon2 fallback
python -c "import reedsolo; print('[OK] reedsolo')" 2>nul || echo [WARN] reedsolo disabled
python -c "import pyqtgraph; print('[OK] pyqtgraph')" 2>nul || echo [WARN] pyqtgraph fallback

echo.
echo ============================================================
echo  Installation Complete!
echo  Run run.bat to start UltraCompressor v3.0
echo ============================================================
echo.
echo NOTE: RAR support needs UnRAR from https://www.rarlab.com/rar_add.htm
echo.
pause
