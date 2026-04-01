@echo off
chcp 65001 > nul
setlocal EnableDelayedExpansion

:: ============================================================
::  UltraCompressor v3.0 - 자동 빌드 + 설치
::
::  이 배치 파일 하나로 모든 것이 자동으로 됩니다:
::  1) Python 설치 확인
::  2) 필수 패키지 설치 (PyQt6, PyInstaller 등)
::  3) UltraCompressor.exe 빌드
::  4) Windows 탐색기 우클릭 메뉴 등록
::  5) 바탕화면 바로가기 생성
:: ============================================================

title UltraCompressor v3.0 - 자동 빌드 및 설치

set "APP_DIR=%~dp0"
if "%APP_DIR:~-1%"=="\" set "APP_DIR=%APP_DIR:~0,-1%"
set "EXE_OUT=%APP_DIR%\dist\UltraCompressor.exe"
set "FINAL_EXE=%APP_DIR%\UltraCompressor.exe"
set "LOG=%APP_DIR%\build_log.txt"

echo.
echo  ╔══════════════════════════════════════════════════════════╗
echo  ║        ⚡ UltraCompressor v3.0  자동 빌드 + 설치         ║
echo  ╚══════════════════════════════════════════════════════════╝
echo.
echo  이 프로그램은 자동으로 다음 작업을 수행합니다:
echo  [1] Python 및 필수 패키지 설치
echo  [2] UltraCompressor.exe 빌드 (약 5~10분)
echo  [3] 우클릭 메뉴 등록
echo  [4] 바탕화면 바로가기 생성
echo.
echo  ※ 인터넷 연결이 필요합니다.
echo  ※ 빌드 완료 후에는 Python 없이도 EXE만으로 실행됩니다.
echo.

:: 이미 EXE가 있으면 빌드 건너뜀
if exist "%FINAL_EXE%" (
    echo  ✅ UltraCompressor.exe 이미 존재합니다.
    echo     크기: 
    for %%F in ("%FINAL_EXE%") do echo       %%~zF bytes
    echo.
    set /p "REBUILD= 다시 빌드하시겠습니까? [Y/N] (기본: N): "
    if /i "!REBUILD!" neq "Y" goto :do_install
    echo.
)

:: ── STEP 1: Python 확인 ──────────────────────────────────────
echo  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo  [1/4] Python 확인 중...
echo  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

set "PYTHON="
for %%C in (py python python3) do (
    if "!PYTHON!"=="" (
        %%C --version >nul 2>&1
        if !errorLevel! equ 0 set "PYTHON=%%C"
    )
)

:: 직접 경로 탐색
if "!PYTHON!"=="" (
    for %%D in (
        "%LOCALAPPDATA%\Programs\Python\Python313"
        "%LOCALAPPDATA%\Programs\Python\Python312"
        "%LOCALAPPDATA%\Programs\Python\Python311"
        "%LOCALAPPDATA%\Programs\Python\Python310"
        "%PROGRAMFILES%\Python313"
        "%PROGRAMFILES%\Python312"
        "%PROGRAMFILES%\Python311"
        "C:\Python313"
        "C:\Python312"
        "C:\Python311"
    ) do (
        if "!PYTHON!"=="" (
            if exist "%%~D\python.exe" set "PYTHON=%%~D\python.exe"
        )
    )
)

if "!PYTHON!"=="" (
    echo.
    echo  ❌ Python이 설치되어 있지 않습니다.
    echo.
    echo  Python을 먼저 설치해야 합니다:
    echo  👉 https://www.python.org/downloads/
    echo.
    echo  ★ 설치 시 반드시 "Add Python to PATH" 체크!
    echo.
    set /p "DL= 지금 Python 다운로드 페이지를 열까요? [Y/N]: "
    if /i "!DL!"=="Y" start https://www.python.org/downloads/
    pause
    exit /b 1
)

for /f "tokens=*" %%V in ('!PYTHON! --version 2^>^&1') do set "PY_VER=%%V"
echo  ✅ !PY_VER! 발견 (경로: !PYTHON!)

:: Python 3.8 이상 확인
!PYTHON! -c "import sys; exit(0 if sys.version_info>=(3,8) else 1)" >nul 2>&1
if %errorLevel% neq 0 (
    echo  ❌ Python 3.8 이상 필요합니다.
    pause & exit /b 1
)

:: ── STEP 2: 필수 패키지 설치 ────────────────────────────────
echo.
echo  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo  [2/4] 필수 패키지 설치 중...
echo  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo.

echo   pip 업그레이드 중...
!PYTHON! -m pip install --upgrade pip --quiet 2>>"%LOG%"

echo   PyInstaller 설치 중...
!PYTHON! -m pip install pyinstaller --quiet 2>>"%LOG%"
if !errorLevel! neq 0 (
    echo  ❌ PyInstaller 설치 실패. 로그: %LOG%
    pause & exit /b 1
)
echo   ✅ PyInstaller 설치 완료

echo   PyQt6 설치 중...
!PYTHON! -m pip install PyQt6 --quiet 2>>"%LOG%"
echo   ✅ PyQt6

echo   나머지 패키지 설치 중...
if exist "%APP_DIR%\requirements.txt" (
    !PYTHON! -m pip install -r "%APP_DIR%\requirements.txt" --quiet 2>>"%LOG%"
) else (
    !PYTHON! -m pip install zstandard pycryptodome argon2-cffi py7zr pyqtgraph rarfile psutil zxcvbn --quiet 2>>"%LOG%"
)
echo   ✅ 패키지 설치 완료
echo.

:: ── STEP 3: 아이콘 생성 ─────────────────────────────────────
if exist "%APP_DIR%\utils\icon_gen.py" (
    !PYTHON! "%APP_DIR%\utils\icon_gen.py" --force >nul 2>&1
    if exist "%APP_DIR%\assets\icon.ico" (
        echo   ✅ 아이콘 준비 완료
    )
)

:: ── STEP 4: EXE 빌드 ────────────────────────────────────────
echo  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo  [3/4] UltraCompressor.exe 빌드 중...
echo        (처음 빌드 시 5~10분 소요됩니다. 잠시 기다려 주세요)
echo  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo.

:: 이전 빌드 정리
if exist "%APP_DIR%\build_temp"  rmdir /s /q "%APP_DIR%\build_temp"  2>nul
if exist "%APP_DIR%\dist"        rmdir /s /q "%APP_DIR%\dist"        2>nul

:: PyInstaller 실행
if exist "%APP_DIR%\UltraCompressor.spec" (
    !PYTHON! -m PyInstaller "%APP_DIR%\UltraCompressor.spec" ^
        --distpath "%APP_DIR%\dist" ^
        --workpath "%APP_DIR%\build_temp" ^
        --noconfirm ^
        --log-level WARN ^
        2>>"%LOG%"
) else (
    !PYTHON! -m PyInstaller ^
        --onefile ^
        --windowed ^
        --name "UltraCompressor" ^
        --icon "%APP_DIR%\assets\icon.ico" ^
        --distpath "%APP_DIR%\dist" ^
        --workpath "%APP_DIR%\build_temp" ^
        --noconfirm ^
        --log-level WARN ^
        --add-data "%APP_DIR%\assets;assets" ^
        --hidden-import PyQt6 ^
        --hidden-import PyQt6.QtCore ^
        --hidden-import PyQt6.QtGui ^
        --hidden-import PyQt6.QtWidgets ^
        --hidden-import zstandard ^
        --hidden-import py7zr ^
        --hidden-import Crypto.Cipher.AES ^
        --hidden-import argon2 ^
        --hidden-import psutil ^
        --hidden-import zxcvbn ^
        "%APP_DIR%\main.py" ^
        2>>"%LOG%"
)

:: 빌드 결과 확인
if not exist "%EXE_OUT%" (
    echo.
    echo  ❌ 빌드 실패! 오류 로그를 확인하세요:
    echo     %LOG%
    echo.
    echo  일반적인 해결 방법:
    echo    - install.bat 을 다시 실행
    echo    - 바이러스 백신이 차단하는 경우 → 잠시 비활성화
    echo    - 디스크 여유 공간 확인 (최소 500MB 필요)
    pause
    exit /b 1
)

:: EXE를 앱 루트로 복사
copy /y "%EXE_OUT%" "%FINAL_EXE%" >nul
echo.
echo  ✅ UltraCompressor.exe 빌드 완료!
for %%F in ("%FINAL_EXE%") do echo     파일 크기: %%~zF bytes
echo.

:: 임시 빌드 폴더 정리
rmdir /s /q "%APP_DIR%\build_temp" 2>nul
rmdir /s /q "%APP_DIR%\dist"       2>nul

:do_install
:: ── STEP 4: 우클릭 메뉴 등록 ────────────────────────────────
echo  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo  [4/4] Windows 탐색기 우클릭 메뉴 등록
echo  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo.
echo  파일/폴더 우클릭 시 추가되는 메뉴:
echo    ⚡ UltraCompressor v3.0
echo      ├ 압축하기 (.ultz)
echo      ├ 여기에 풀기
echo      ├ 폴더 선택 후 풀기...
echo      └ UltraCompressor 열기
echo.
echo  ※ 관리자 권한이 필요합니다. UAC 창이 나타나면 "예" 클릭
echo.

:: .reg 파일 직접 생성 (Python 없이도 동작)
set "REG_FILE=%APP_DIR%\register_menu.reg"
set "EXE_ESC=%FINAL_EXE:\=\\%"

> "%REG_FILE%" echo Windows Registry Editor Version 5.00
>> "%REG_FILE%" echo.
>> "%REG_FILE%" echo ; UltraCompressor v3.0 - Windows 11 우클릭 메뉴 (Extended 키 없음 = 즉시 표시)
>> "%REG_FILE%" echo.
>> "%REG_FILE%" echo [HKEY_CLASSES_ROOT\*\shell\UltraCompressor]
>> "%REG_FILE%" echo @="UltraCompressor v3.0"
>> "%REG_FILE%" echo "MUIVerb"="UltraCompressor v3.0"
>> "%REG_FILE%" echo "SubCommands"=""
>> "%REG_FILE%" echo "Icon"="\"%EXE_ESC%\",0"
>> "%REG_FILE%" echo.
>> "%REG_FILE%" echo [HKEY_CLASSES_ROOT\*\shell\UltraCompressor\shell]
>> "%REG_FILE%" echo.
>> "%REG_FILE%" echo [HKEY_CLASSES_ROOT\*\shell\UltraCompressor\shell\01_compress]
>> "%REG_FILE%" echo @="압축하기 (.ultz)"
>> "%REG_FILE%" echo "Icon"="\"%EXE_ESC%\",0"
>> "%REG_FILE%" echo.
>> "%REG_FILE%" echo [HKEY_CLASSES_ROOT\*\shell\UltraCompressor\shell\01_compress\command]
>> "%REG_FILE%" echo @="\"%EXE_ESC%\" \"--compress\" \"%%1\""
>> "%REG_FILE%" echo.
>> "%REG_FILE%" echo [HKEY_CLASSES_ROOT\*\shell\UltraCompressor\shell\02_extract_here]
>> "%REG_FILE%" echo @="여기에 풀기"
>> "%REG_FILE%" echo "Icon"="\"%EXE_ESC%\",0"
>> "%REG_FILE%" echo.
>> "%REG_FILE%" echo [HKEY_CLASSES_ROOT\*\shell\UltraCompressor\shell\02_extract_here\command]
>> "%REG_FILE%" echo @="\"%EXE_ESC%\" \"--extract-here\" \"%%1\""
>> "%REG_FILE%" echo.
>> "%REG_FILE%" echo [HKEY_CLASSES_ROOT\*\shell\UltraCompressor\shell\03_extract_to]
>> "%REG_FILE%" echo @="폴더 선택 후 풀기..."
>> "%REG_FILE%" echo "Icon"="\"%EXE_ESC%\",0"
>> "%REG_FILE%" echo.
>> "%REG_FILE%" echo [HKEY_CLASSES_ROOT\*\shell\UltraCompressor\shell\03_extract_to\command]
>> "%REG_FILE%" echo @="\"%EXE_ESC%\" \"--extract-to\" \"%%1\""
>> "%REG_FILE%" echo.
>> "%REG_FILE%" echo [HKEY_CLASSES_ROOT\*\shell\UltraCompressor\shell\04_open_gui]
>> "%REG_FILE%" echo @="UltraCompressor 열기"
>> "%REG_FILE%" echo "Icon"="\"%EXE_ESC%\",0"
>> "%REG_FILE%" echo.
>> "%REG_FILE%" echo [HKEY_CLASSES_ROOT\*\shell\UltraCompressor\shell\04_open_gui\command]
>> "%REG_FILE%" echo @="\"%EXE_ESC%\" \"%%1\""
>> "%REG_FILE%" echo.
>> "%REG_FILE%" echo [HKEY_CLASSES_ROOT\Directory\shell\UltraCompressor]
>> "%REG_FILE%" echo @="UltraCompressor v3.0"
>> "%REG_FILE%" echo "MUIVerb"="UltraCompressor v3.0"
>> "%REG_FILE%" echo "SubCommands"=""
>> "%REG_FILE%" echo "Icon"="\"%EXE_ESC%\",0"
>> "%REG_FILE%" echo.
>> "%REG_FILE%" echo [HKEY_CLASSES_ROOT\Directory\shell\UltraCompressor\shell]
>> "%REG_FILE%" echo.
>> "%REG_FILE%" echo [HKEY_CLASSES_ROOT\Directory\shell\UltraCompressor\shell\01_compress_folder]
>> "%REG_FILE%" echo @="폴더 압축하기 (.ultz)"
>> "%REG_FILE%" echo "Icon"="\"%EXE_ESC%\",0"
>> "%REG_FILE%" echo.
>> "%REG_FILE%" echo [HKEY_CLASSES_ROOT\Directory\shell\UltraCompressor\shell\01_compress_folder\command]
>> "%REG_FILE%" echo @="\"%EXE_ESC%\" \"--compress\" \"%%1\""
>> "%REG_FILE%" echo.
>> "%REG_FILE%" echo [HKEY_CLASSES_ROOT\Directory\shell\UltraCompressor\shell\02_open_gui]
>> "%REG_FILE%" echo @="UltraCompressor 열기"
>> "%REG_FILE%" echo "Icon"="\"%EXE_ESC%\",0"
>> "%REG_FILE%" echo.
>> "%REG_FILE%" echo [HKEY_CLASSES_ROOT\Directory\shell\UltraCompressor\shell\02_open_gui\command]
>> "%REG_FILE%" echo @="\"%EXE_ESC%\" \"%%1\""
>> "%REG_FILE%" echo.
>> "%REG_FILE%" echo [HKEY_CLASSES_ROOT\Directory\Background\shell\UltraCompressor]
>> "%REG_FILE%" echo @="UltraCompressor v3.0 열기"
>> "%REG_FILE%" echo "Icon"="\"%EXE_ESC%\",0"
>> "%REG_FILE%" echo.
>> "%REG_FILE%" echo [HKEY_CLASSES_ROOT\Directory\Background\shell\UltraCompressor\command]
>> "%REG_FILE%" echo @="\"%EXE_ESC%\""

:: 관리자 권한으로 레지스트리 등록
net session >nul 2>&1
if %errorLevel% equ 0 (
    reg import "%REG_FILE%" >nul 2>&1
    if !errorLevel! equ 0 (
        echo  ✅ 우클릭 메뉴 등록 완료!
    ) else (
        echo  ⚠  레지스트리 등록 실패. register_menu.bat 을 관리자 권한으로 실행하세요.
    )
) else (
    echo  UAC 권한 요청 중...
    powershell -Command "Start-Process 'reg' -ArgumentList 'import \"%REG_FILE%\"' -Verb RunAs -Wait" >nul 2>&1
    if !errorLevel! equ 0 (
        echo  ✅ 우클릭 메뉴 등록 완료!
    ) else (
        echo  ⚠  자동 등록 실패.
        echo     [수동 등록] register_menu.bat 을 우클릭 → 관리자 권한으로 실행
    )
)

:: ── 바탕화면 바로가기 생성 ──────────────────────────────────
echo.
set /p "SHORTCUT= 바탕화면 바로가기를 만들까요? [Y/N] (기본: Y): "
if /i "!SHORTCUT!"=="" set "SHORTCUT=Y"
if /i "!SHORTCUT!"=="Y" (
    powershell -Command ^
        "$s=(New-Object -COM WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\UltraCompressor v3.0.lnk');$s.TargetPath='%FINAL_EXE%';$s.WorkingDirectory='%APP_DIR%';$s.Description='UltraCompressor v3.0';$s.Save()" ^
        >nul 2>&1
    if !errorLevel! equ 0 (
        echo  ✅ 바탕화면 바로가기 생성 완료
    ) else (
        echo  ⚠  바로가기 생성 실패 (수동으로 만드세요)
    )
)

:: ── 완료 ────────────────────────────────────────────────────
echo.
echo  ╔══════════════════════════════════════════════════════════╗
echo  ║              ✅ 설치 완료!                               ║
echo  ╚══════════════════════════════════════════════════════════╝
echo.
echo  사용 방법:
echo    ▸ 바탕화면 'UltraCompressor v3.0' 아이콘 더블클릭
echo    ▸ 파일/폴더 우클릭 → UltraCompressor v3.0
echo.
echo  제거 방법:
echo    ▸ uninstall.bat 실행
echo    ▸ 또는 "%FINAL_EXE%" --uninstall
echo.
echo  ※ 이제 Python 없이 EXE 파일만으로 사용 가능합니다.
echo.

set /p "RUN_NOW= 지금 실행하시겠습니까? [Y/N] (기본: Y): "
if /i "!RUN_NOW!"=="" set "RUN_NOW=Y"
if /i "!RUN_NOW!"=="Y" start "" "%FINAL_EXE%"

echo.
pause
endlocal
