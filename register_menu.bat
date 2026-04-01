@echo off
chcp 65001 > nul
setlocal EnableDelayedExpansion

title UltraCompressor - 우클릭 메뉴 등록

set "APP_DIR=%~dp0"
if "%APP_DIR:~-1%"=="\" set "APP_DIR=%APP_DIR:~0,-1%"
set "FINAL_EXE=%APP_DIR%\UltraCompressor.exe"
set "REG_FILE=%APP_DIR%\register_menu.reg"

echo.
echo  ╔══════════════════════════════════════════════════════╗
echo  ║   UltraCompressor v3.0 - 우클릭 메뉴 등록           ║
echo  ╚══════════════════════════════════════════════════════╝
echo.

:: EXE 존재 확인
if not exist "%FINAL_EXE%" (
    echo  ❌ UltraCompressor.exe 를 찾을 수 없습니다.
    echo     먼저 build_and_install.bat 을 실행하세요.
    pause & exit /b 1
)
echo  ✅ UltraCompressor.exe 확인

:: EXE 경로 이스케이프 (백슬래시 → 이중 백슬래시)
set "EXE_ESC=%FINAL_EXE:\=\\%"

echo  레지스트리 파일 생성 중...

:: UTF-16 LE BOM 없이 ANSI로 생성 (reg import 는 UTF-16 또는 ANSI 모두 지원)
(
echo Windows Registry Editor Version 5.00
echo.
echo ; UltraCompressor v3.0 우클릭 메뉴
echo ; Extended 키 없음 = Windows 11 첫 번째 메뉴에 바로 표시
echo.
echo [HKEY_CLASSES_ROOT\*\shell\UltraCompressor]
echo @="UltraCompressor v3.0"
echo "MUIVerb"="UltraCompressor v3.0"
echo "SubCommands"=""
echo "Icon"="\"%EXE_ESC%\",0"
echo.
echo [HKEY_CLASSES_ROOT\*\shell\UltraCompressor\shell]
echo.
echo [HKEY_CLASSES_ROOT\*\shell\UltraCompressor\shell\01_compress]
echo @="압축하기 ^(.ultz^)"
echo "Icon"="\"%EXE_ESC%\",0"
echo.
echo [HKEY_CLASSES_ROOT\*\shell\UltraCompressor\shell\01_compress\command]
echo @="\"%EXE_ESC%\" \"--compress\" \"%%1\""
echo.
echo [HKEY_CLASSES_ROOT\*\shell\UltraCompressor\shell\02_extract_here]
echo @="여기에 풀기"
echo "Icon"="\"%EXE_ESC%\",0"
echo.
echo [HKEY_CLASSES_ROOT\*\shell\UltraCompressor\shell\02_extract_here\command]
echo @="\"%EXE_ESC%\" \"--extract-here\" \"%%1\""
echo.
echo [HKEY_CLASSES_ROOT\*\shell\UltraCompressor\shell\03_extract_to]
echo @="폴더 선택 후 풀기..."
echo "Icon"="\"%EXE_ESC%\",0"
echo.
echo [HKEY_CLASSES_ROOT\*\shell\UltraCompressor\shell\03_extract_to\command]
echo @="\"%EXE_ESC%\" \"--extract-to\" \"%%1\""
echo.
echo [HKEY_CLASSES_ROOT\*\shell\UltraCompressor\shell\04_open]
echo @="UltraCompressor 열기"
echo "Icon"="\"%EXE_ESC%\",0"
echo.
echo [HKEY_CLASSES_ROOT\*\shell\UltraCompressor\shell\04_open\command]
echo @="\"%EXE_ESC%\" \"%%1\""
echo.
echo [HKEY_CLASSES_ROOT\Directory\shell\UltraCompressor]
echo @="UltraCompressor v3.0"
echo "MUIVerb"="UltraCompressor v3.0"
echo "SubCommands"=""
echo "Icon"="\"%EXE_ESC%\",0"
echo.
echo [HKEY_CLASSES_ROOT\Directory\shell\UltraCompressor\shell]
echo.
echo [HKEY_CLASSES_ROOT\Directory\shell\UltraCompressor\shell\01_compress_folder]
echo @="폴더 압축하기 ^(.ultz^)"
echo "Icon"="\"%EXE_ESC%\",0"
echo.
echo [HKEY_CLASSES_ROOT\Directory\shell\UltraCompressor\shell\01_compress_folder\command]
echo @="\"%EXE_ESC%\" \"--compress\" \"%%1\""
echo.
echo [HKEY_CLASSES_ROOT\Directory\shell\UltraCompressor\shell\02_open]
echo @="UltraCompressor 열기"
echo "Icon"="\"%EXE_ESC%\",0"
echo.
echo [HKEY_CLASSES_ROOT\Directory\shell\UltraCompressor\shell\02_open\command]
echo @="\"%EXE_ESC%\" \"%%1\""
echo.
echo [HKEY_CLASSES_ROOT\Directory\Background\shell\UltraCompressor]
echo @="UltraCompressor v3.0 열기"
echo "Icon"="\"%EXE_ESC%\",0"
echo.
echo [HKEY_CLASSES_ROOT\Directory\Background\shell\UltraCompressor\command]
echo @="\"%EXE_ESC%\""
) > "%REG_FILE%"

:: 관리자 권한 확인 후 등록
net session >nul 2>&1
if %errorLevel% equ 0 (
    reg import "%REG_FILE%" >nul 2>&1
    if !errorLevel! equ 0 (
        echo  ✅ 우클릭 메뉴 등록 완료!
        echo.
        echo  이제 파일이나 폴더를 우클릭하면
        echo  "UltraCompressor v3.0" 메뉴가 바로 보입니다.
    ) else (
        echo  ❌ 등록 실패. register_menu.reg 를 직접 실행하세요.
    )
) else (
    echo  관리자 권한 요청 중... UAC 창에서 "예" 를 클릭하세요.
    powershell -Command "Start-Process 'reg' -ArgumentList 'import \"%REG_FILE%\"' -Verb RunAs -Wait" >nul 2>&1
    if !errorLevel! equ 0 (
        echo  ✅ 우클릭 메뉴 등록 완료!
    ) else (
        echo  ⚠  자동 등록 실패.
        echo     "%REG_FILE%" 를 더블클릭하여 수동 등록하세요.
    )
)

echo.
pause
endlocal
