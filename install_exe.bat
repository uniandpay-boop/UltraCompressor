@echo off
chcp 65001 > nul
setlocal EnableDelayedExpansion

title UltraCompressor v3.0 EXE - 설치 프로그램

echo.
echo  ============================================================
echo   ⚡ UltraCompressor v3.0  EXE 설치 프로그램
echo  ============================================================
echo.
echo  Python이 필요 없는 독립 실행 버전입니다.
echo.

set "APP_DIR=%~dp0"
if "%APP_DIR:~-1%"=="\" set "APP_DIR=%APP_DIR:~0,-1%"

:: EXE 존재 확인
if not exist "%APP_DIR%\UltraCompressor.exe" (
    echo  [오류] UltraCompressor.exe 를 찾을 수 없습니다.
    echo  경로: %APP_DIR%
    echo.
    echo  build_exe.bat 을 먼저 실행하여 EXE 를 빌드하세요.
    pause
    exit /b 1
)

echo  [OK] UltraCompressor.exe 발견
for %%F in ("%APP_DIR%\UltraCompressor.exe") do (
    echo  파일 크기: %%~zF bytes
)
echo.

:: ── 우클릭 메뉴 등록 ─────────────────────────────────────────
echo  ============================================================
echo   Windows 탐색기 우클릭 메뉴 등록
echo  ============================================================
echo.
echo  파일/폴더를 우클릭하면 아래 메뉴가 추가됩니다:
echo    ⚡ UltraCompressor v3.0
echo      ├ 압축하기 (.ultz)
echo      ├ 여기에 풀기
echo      ├ 폴더 선택 후 풀기...
echo      └ UltraCompressor 열기
echo.
echo  ※ Windows 11: 우클릭 시 바로 표시 (추가 옵션 표시 불필요)
echo  ※ 관리자 권한이 필요합니다.
echo.

set /p "REG_CHOICE= 등록하시겠습니까? [Y/N] (기본: Y): "
if /i "!REG_CHOICE!"=="" set "REG_CHOICE=Y"
if /i "!REG_CHOICE!"=="Y" (
    echo.
    echo  관리자 권한으로 메뉴 등록 중...
    net session >nul 2>&1
    if !errorLevel! neq 0 (
        echo  [안내] UAC 창이 나타나면 "예" 를 클릭하세요.
        powershell -Command "Start-Process '%APP_DIR%\UltraCompressor.exe' -ArgumentList '--register-menu' -Verb RunAs -Wait"
    ) else (
        "%APP_DIR%\UltraCompressor.exe" --register-menu
    )
    echo.
    if !errorLevel! equ 0 (
        echo  [완료] 우클릭 메뉴 등록 성공!
    ) else (
        echo  [안내] 자동 등록 실패 시 register_menu.bat 을 관리자 권한으로 실행하세요.
    )
) else (
    echo  [건너뜀] 나중에 register_menu.bat 으로 등록할 수 있습니다.
)

echo.
echo  ============================================================
echo   ✅ 설치 완료!
echo  ============================================================
echo.
echo  실행 방법:
echo    - UltraCompressor.exe 를 더블클릭
echo    - 파일/폴더 우클릭 → UltraCompressor v3.0
echo.
echo  제거 방법:
echo    - uninstall.bat 실행
echo    - 또는 UltraCompressor.exe --uninstall
echo.
echo  ============================================================
echo.

:: 프로그램 바로 실행 여부
set /p "RUN_NOW= 지금 실행하시겠습니까? [Y/N] (기본: Y): "
if /i "!RUN_NOW!"=="" set "RUN_NOW=Y"
if /i "!RUN_NOW!"=="Y" (
    start "" "%APP_DIR%\UltraCompressor.exe"
)

echo.
pause
endlocal
