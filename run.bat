@echo off
chcp 65001 > nul
setlocal EnableDelayedExpansion

:: ── UltraCompressor v3.0 실행 스크립트 ──────────────────────
set "APP_DIR=%~dp0"
if "%APP_DIR:~-1%"=="\" set "APP_DIR=%APP_DIR:~0,-1%"
set "MAIN_PY=%APP_DIR%\main.py"
set "LOG_FILE=%APP_DIR%\ultracompressor.log"

:: main.py 존재 확인
if not exist "%MAIN_PY%" (
    echo.
    echo  [오류] main.py 를 찾을 수 없습니다.
    echo  경로: %MAIN_PY%
    echo.
    echo  install.bat 을 먼저 실행하세요.
    pause
    exit /b 1
)

:: ── Python 탐지 (우선순위 순) ────────────────────────────────
set "PYTHON_EXE="

:: 1) py launcher (Windows 권장)
py --version > nul 2>&1
if %errorLevel% equ 0 (
    set "PYTHON_EXE=py"
    goto :run_app
)

:: 2) python
python --version > nul 2>&1
if %errorLevel% equ 0 (
    set "PYTHON_EXE=python"
    goto :run_app
)

:: 3) python3
python3 --version > nul 2>&1
if %errorLevel% equ 0 (
    set "PYTHON_EXE=python3"
    goto :run_app
)

:: 4) 일반적인 설치 경로 직접 탐색
for %%d in (
    "%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python310\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python39\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python38\python.exe"
    "C:\Python313\python.exe"
    "C:\Python312\python.exe"
    "C:\Python311\python.exe"
    "C:\Python310\python.exe"
    "C:\Python39\python.exe"
    "C:\Python38\python.exe"
    "%PROGRAMFILES%\Python313\python.exe"
    "%PROGRAMFILES%\Python312\python.exe"
    "%PROGRAMFILES%\Python311\python.exe"
    "%PROGRAMFILES%\Python310\python.exe"
) do (
    if exist %%d (
        set "PYTHON_EXE=%%d"
        goto :run_app
    )
)

:: Python 없음 → install.bat 안내
echo.
echo  ============================================================
echo   [오류] Python을 찾을 수 없습니다.
echo  ============================================================
echo.
echo  해결 방법:
echo   1. install.bat 을 실행하여 Python 및 패키지를 설치하세요.
echo   2. 또는 https://www.python.org/downloads/ 에서 Python 설치 후
echo      이 파일을 다시 실행하세요.
echo.
set /p "INSTALL_NOW= install.bat 을 지금 실행하시겠습니까? [Y/N]: "
if /i "!INSTALL_NOW!"=="Y" (
    call "%APP_DIR%\install.bat"
) else (
    pause
)
exit /b 1

:run_app
:: ── PyQt6 설치 확인 ──────────────────────────────────────────
%PYTHON_EXE% -c "import PyQt6" > nul 2>&1
if %errorLevel% neq 0 (
    echo.
    echo  [경고] PyQt6 가 설치되지 않았습니다.
    echo.
    set /p "INSTALL_NOW= install.bat 으로 설치하시겠습니까? [Y/N]: "
    if /i "!INSTALL_NOW!"=="Y" (
        call "%APP_DIR%\install.bat"
        exit /b
    )
    echo  계속 실행합니다 (오류가 발생할 수 있습니다)...
    echo.
)

:: ── 앱 실행 (GUI 창 표시, 콘솔 숨김) ────────────────────────
:: pythonw.exe 가 있으면 콘솔 창 없이 실행
set "PYTHON_DIR=%PYTHON_EXE%"
for %%F in ("%PYTHON_EXE%") do set "PYTHON_DIR=%%~dpF"

if exist "%PYTHON_DIR%pythonw.exe" (
    :: 콘솔 없이 GUI 실행
    start "" "%PYTHON_DIR%pythonw.exe" "%MAIN_PY%" %*
) else (
    :: 일반 python 으로 실행 (콘솔 창 최소화)
    start /min "" %PYTHON_EXE% "%MAIN_PY%" %*
)

:: 실행 오류 체크 (짧은 대기 후)
timeout /t 2 /nobreak > nul
tasklist /FI "IMAGENAME eq python.exe" 2>nul | find /I "python.exe" > nul
tasklist /FI "IMAGENAME eq pythonw.exe" 2>nul | find /I "pythonw.exe" > nul

:: 로그 파일에 실행 기록
echo 실행: %date% %time% >> "%LOG_FILE%" 2>nul

endlocal
