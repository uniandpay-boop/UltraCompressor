@echo off
chcp 65001 > nul
setlocal EnableDelayedExpansion

title UltraCompressor v3.0 - EXE 빌더

echo.
echo  ============================================================
echo   ⚡ UltraCompressor v3.0  EXE 빌드
echo  ============================================================
echo.

set "APP_DIR=%~dp0"
if "%APP_DIR:~-1%"=="\" set "APP_DIR=%APP_DIR:~0,-1%"
set "DIST_DIR=%APP_DIR%\dist"
set "BUILD_DIR=%APP_DIR%\build_temp"
set "LOG_FILE=%APP_DIR%\build_log.txt"
set "SPEC_FILE=%APP_DIR%\UltraCompressor.spec"

echo [정보] 빌드 경로: %APP_DIR%
echo [정보] 출력 경로: %DIST_DIR%
echo.

:: ── Python 탐지 ──────────────────────────────────────────────
set "PYTHON_EXE="
py --version > nul 2>&1
if %errorLevel% equ 0 ( set "PYTHON_EXE=py" & goto :py_ok )
python --version > nul 2>&1
if %errorLevel% equ 0 ( set "PYTHON_EXE=python" & goto :py_ok )
python3 --version > nul 2>&1
if %errorLevel% equ 0 ( set "PYTHON_EXE=python3" & goto :py_ok )
echo [오류] Python을 찾을 수 없습니다. install.bat 을 먼저 실행하세요.
pause & exit /b 1

:py_ok
echo [OK] Python: %PYTHON_EXE%

:: ── PyInstaller 설치 확인 ─────────────────────────────────────
%PYTHON_EXE% -c "import PyInstaller" > nul 2>&1
if %errorLevel% neq 0 (
    echo [1/4] PyInstaller 설치 중...
    %PYTHON_EXE% -m pip install pyinstaller --quiet
    if !errorLevel! neq 0 (
        echo [오류] PyInstaller 설치 실패
        pause & exit /b 1
    )
    echo  [OK] PyInstaller 설치 완료
) else (
    echo [1/4] PyInstaller 이미 설치됨
)

:: ── 아이콘 생성 ──────────────────────────────────────────────
echo [2/4] 아이콘 생성 중...
%PYTHON_EXE% "%APP_DIR%\utils\icon_gen.py" > nul 2>&1
if %errorLevel% equ 0 (
    echo  [OK] 아이콘 생성 완료
) else (
    echo  [정보] 아이콘 생성 건너뜀 (Pillow 미설치 또는 이미 존재)
)

:: ── 이전 빌드 정리 ───────────────────────────────────────────
echo [3/4] 이전 빌드 정리 중...
if exist "%BUILD_DIR%" rmdir /s /q "%BUILD_DIR%"
if exist "%DIST_DIR%\UltraCompressor.exe" del /f /q "%DIST_DIR%\UltraCompressor.exe"

:: ── PyInstaller 빌드 ──────────────────────────────────────────
echo [4/4] EXE 빌드 중... (3~10분 소요)
echo.
%PYTHON_EXE% -m PyInstaller ^
    "%SPEC_FILE%" ^
    --distpath "%DIST_DIR%" ^
    --workpath "%BUILD_DIR%" ^
    --noconfirm ^
    --log-level WARN ^
    2>&1 | tee "%LOG_FILE%"

if not exist "%DIST_DIR%\UltraCompressor.exe" (
    echo.
    echo  ============================================================
    echo   [오류] 빌드 실패!
    echo  ============================================================
    echo  로그: %LOG_FILE%
    echo.
    pause
    exit /b 1
)

:: ── 배포 패키지 조립 ─────────────────────────────────────────
echo.
echo  EXE 빌드 성공! 배포 패키지 조립 중...

set "PKG_DIR=%APP_DIR%\UltraCompressor_Release"
if exist "%PKG_DIR%" rmdir /s /q "%PKG_DIR%"
mkdir "%PKG_DIR%"

:: EXE 복사
copy "%DIST_DIR%\UltraCompressor.exe" "%PKG_DIR%\" > nul

:: 배치 파일 복사 (EXE용으로 교체됨)
copy "%APP_DIR%\install_exe.bat"     "%PKG_DIR%\install.bat"     > nul 2>&1
if not exist "%PKG_DIR%\install.bat" copy "%APP_DIR%\install.bat" "%PKG_DIR%\install.bat" > nul
copy "%APP_DIR%\uninstall.bat"       "%PKG_DIR%\" > nul 2>&1
copy "%APP_DIR%\register_menu.bat"   "%PKG_DIR%\" > nul 2>&1
copy "%APP_DIR%\unregister_menu.bat" "%PKG_DIR%\" > nul 2>&1

:: README 복사
if exist "%APP_DIR%\README.md" copy "%APP_DIR%\README.md" "%PKG_DIR%\" > nul

echo.
echo  ============================================================
echo   ✅ 빌드 완료!
echo  ============================================================
echo.
echo  출력 위치: %PKG_DIR%
echo.
echo  파일 목록:
dir "%PKG_DIR%" /b
echo.

:: install.bat 실행 여부
set /p "RUN_INSTALL= 지금 install.bat을 실행하여 메뉴 등록하시겠습니까? [Y/N]: "
if /i "!RUN_INSTALL!"=="Y" (
    start "" "%PKG_DIR%\install.bat"
)

echo.
pause
endlocal
