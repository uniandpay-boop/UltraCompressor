@echo off
chcp 65001 > nul
setlocal EnableDelayedExpansion

title UltraCompressor - 우클릭 메뉴 제거

set "APP_DIR=%~dp0"
if "%APP_DIR:~-1%"=="\" set "APP_DIR=%APP_DIR:~0,-1%"
set "REG_FILE=%APP_DIR%\unregister_menu.reg"

echo.
echo  ╔══════════════════════════════════════════════════════╗
echo  ║   UltraCompressor v3.0 - 우클릭 메뉴 제거           ║
echo  ╚══════════════════════════════════════════════════════╝
echo.

(
echo Windows Registry Editor Version 5.00
echo.
echo ; UltraCompressor 우클릭 메뉴 완전 제거
echo.
echo [-HKEY_CLASSES_ROOT\*\shell\UltraCompressor]
echo [-HKEY_CLASSES_ROOT\Directory\shell\UltraCompressor]
echo [-HKEY_CLASSES_ROOT\Directory\Background\shell\UltraCompressor]
) > "%REG_FILE%"

net session >nul 2>&1
if %errorLevel% equ 0 (
    reg import "%REG_FILE%" >nul 2>&1
    if !errorLevel! equ 0 (
        echo  ✅ 우클릭 메뉴 제거 완료
    ) else (
        echo  ❌ 제거 실패
    )
) else (
    powershell -Command "Start-Process 'reg' -ArgumentList 'import \"%REG_FILE%\"' -Verb RunAs -Wait" >nul 2>&1
    if !errorLevel! equ 0 (
        echo  ✅ 우클릭 메뉴 제거 완료
    ) else (
        echo  ⚠  "%REG_FILE%" 를 더블클릭하여 수동 제거하세요.
    )
)
echo.
pause
endlocal
