@echo off
chcp 65001 > nul
setlocal EnableDelayedExpansion

title UltraCompressor v3.0 - 언인스톨

set "APP_DIR=%~dp0"
if "%APP_DIR:~-1%"=="\" set "APP_DIR=%APP_DIR:~0,-1%"

echo.
echo  ╔══════════════════════════════════════════════════════════╗
echo  ║         ⚡ UltraCompressor v3.0  언인스톨               ║
echo  ╚══════════════════════════════════════════════════════════╝
echo.
echo  설치 경로: %APP_DIR%
echo.
echo  제거 항목:
echo    [1] Windows 탐색기 우클릭 메뉴
echo    [2] 바탕화면 바로가기
echo    [3] 로그 파일
echo    [4] 프로그램 폴더 (선택)
echo.

set /p "CONFIRM= 제거하시겠습니까? [Y/N] (기본: N): "
if /i "!CONFIRM!" neq "Y" (
    echo  취소되었습니다.
    pause & exit /b 0
)
echo.

:: ── [1] 프로세스 종료 ────────────────────────────────────────
echo  [1/4] 실행 중인 UltraCompressor 종료 중...
taskkill /F /IM "UltraCompressor.exe" >nul 2>&1
echo   완료 (실행 중이지 않으면 무시)

:: ── [2] 우클릭 메뉴 제거 ────────────────────────────────────
echo  [2/4] 우클릭 메뉴 제거 중...
set "UNREG_REG=%APP_DIR%\unregister_menu.reg"

(
echo Windows Registry Editor Version 5.00
echo.
echo [-HKEY_CLASSES_ROOT\*\shell\UltraCompressor]
echo [-HKEY_CLASSES_ROOT\Directory\shell\UltraCompressor]
echo [-HKEY_CLASSES_ROOT\Directory\Background\shell\UltraCompressor]
) > "%UNREG_REG%"

net session >nul 2>&1
if !errorLevel! equ 0 (
    reg import "%UNREG_REG%" >nul 2>&1
) else (
    powershell -Command "Start-Process 'reg' -ArgumentList 'import \"%UNREG_REG%\"' -Verb RunAs -Wait" >nul 2>&1
)
if !errorLevel! equ 0 (
    echo   ✅ 우클릭 메뉴 제거 완료
) else (
    echo   ⚠  수동으로 unregister_menu.bat 실행 필요
)

:: ── [3] 바탕화면 바로가기 삭제 ──────────────────────────────
echo  [3/4] 바탕화면 바로가기 삭제 중...
set "SHORTCUT=%USERPROFILE%\Desktop\UltraCompressor v3.0.lnk"
if exist "%SHORTCUT%" (
    del /f /q "%SHORTCUT%" >nul 2>&1
    echo   ✅ 바로가기 삭제 완료
) else (
    echo   (바로가기 없음)
)

:: ── [4] 로그 파일 삭제 ──────────────────────────────────────
echo  [4/4] 로그 파일 삭제 중...
del /f /q "%APP_DIR%\ultracompressor.log" >nul 2>&1
del /f /q "%APP_DIR%\build_log.txt"       >nul 2>&1
del /f /q "%APP_DIR%\install_log.txt"     >nul 2>&1
echo   ✅ 완료

:: ── [5] 프로그램 폴더 삭제 여부 ─────────────────────────────
echo.
echo  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo  ⚠  프로그램 폴더를 완전히 삭제하시겠습니까?
echo     경로: %APP_DIR%
echo     (이 작업은 취소할 수 없습니다)
echo  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
set /p "DEL_FOLDER= 폴더 삭제 [Y/N] (기본: N): "
if /i "!DEL_FOLDER!" neq "Y" goto :done

:: 폴더 삭제 (자기 자신이 포함된 폴더이므로 지연 실행)
echo  폴더 삭제 예약 중...
start "" /min cmd /c "timeout /t 2 /nobreak >nul & rmdir /s /q \"%APP_DIR%\" & echo 폴더 삭제 완료"
echo  ✅ 잠시 후 폴더가 삭제됩니다.
goto :final

:done
echo.
echo  프로그램 폴더는 유지됩니다.
echo  필요시 수동으로 삭제하세요: %APP_DIR%

:final
echo.
echo  ╔══════════════════════════════════════════════════════════╗
echo  ║        ✅ UltraCompressor v3.0 제거 완료                ║
echo  ╚══════════════════════════════════════════════════════════╝
echo.
echo  이용해 주셔서 감사합니다.
echo.
pause
endlocal
