@echo off
chcp 65001 > nul
setlocal EnableDelayedExpansion

title UltraCompressor v3.0 - 설치 프로그램

echo.
echo  ============================================================
echo   ⚡ UltraCompressor v3.0  설치 프로그램
echo  ============================================================
echo.

:: ── 설치 디렉토리 설정 ──────────────────────────────────────
set "APP_DIR=%~dp0"
if "%APP_DIR:~-1%"=="\" set "APP_DIR=%APP_DIR:~0,-1%"
set "LOG_FILE=%APP_DIR%\install_log.txt"

echo [정보] 설치 경로: %APP_DIR%
echo [정보] 로그 파일: %LOG_FILE%
echo.

:: ── 로그 초기화 ─────────────────────────────────────────────
echo UltraCompressor v3.0 설치 로그 > "%LOG_FILE%"
echo 설치 시작: %date% %time% >> "%LOG_FILE%"
echo 설치 경로: %APP_DIR% >> "%LOG_FILE%"
echo. >> "%LOG_FILE%"

:: ── Python 탐지 ──────────────────────────────────────────────
echo [1/5] Python 탐지 중...
set "PYTHON_EXE="

:: py launcher 먼저 시도 (Windows 권장)
py --version > nul 2>&1
if %errorLevel% equ 0 (
    set "PYTHON_EXE=py"
    for /f "tokens=*" %%i in ('py --version 2^>^&1') do set "PY_VER=%%i"
    goto :python_found
)

:: python 명령 시도
python --version > nul 2>&1
if %errorLevel% equ 0 (
    set "PYTHON_EXE=python"
    for /f "tokens=*" %%i in ('python --version 2^>^&1') do set "PY_VER=%%i"
    goto :python_found
)

:: python3 명령 시도
python3 --version > nul 2>&1
if %errorLevel% equ 0 (
    set "PYTHON_EXE=python3"
    for /f "tokens=*" %%i in ('python3 --version 2^>^&1') do set "PY_VER=%%i"
    goto :python_found
)

:: Python 없음
echo.
echo  [오류] Python을 찾을 수 없습니다!
echo.
echo  Python 3.8 이상을 설치하세요:
echo  https://www.python.org/downloads/
echo.
echo  설치 후 이 파일을 다시 실행하세요.
echo.
echo [오류] Python 미설치 >> "%LOG_FILE%"
pause
exit /b 1

:python_found
echo  [OK] %PY_VER% 발견: %PYTHON_EXE%
echo [OK] %PY_VER% >> "%LOG_FILE%"

:: ── Python 버전 확인 (3.8+) ──────────────────────────────────
echo [2/5] Python 버전 확인 중...
%PYTHON_EXE% -c "import sys; exit(0 if sys.version_info >= (3,8) else 1)" > nul 2>&1
if %errorLevel% neq 0 (
    echo.
    echo  [오류] Python 3.8 이상이 필요합니다.
    echo  현재 버전: %PY_VER%
    echo  https://www.python.org/downloads/ 에서 최신 버전을 설치하세요.
    echo.
    echo [오류] Python 버전 부족: %PY_VER% >> "%LOG_FILE%"
    pause
    exit /b 1
)
echo  [OK] 버전 확인 완료

:: ── pip 업그레이드 ───────────────────────────────────────────
echo [3/5] pip 업그레이드 중...
%PYTHON_EXE% -m pip install --upgrade pip --quiet >> "%LOG_FILE%" 2>&1
echo  [OK] pip 업그레이드 완료

:: ── 패키지 설치 ──────────────────────────────────────────────
echo [4/5] 필수 패키지 설치 중...
echo.
echo  설치 목록:
echo   - PyQt6          (GUI 프레임워크)
echo   - zstandard      (Zstd 압축 엔진)
echo   - pycryptodome   (AES-256 암호화)
echo   - argon2-cffi    (Argon2id KDF)
echo   - py7zr          (7Z 지원)
echo   - pyqtgraph      (실시간 속도 그래프)
echo   - rarfile        (RAR 지원)
echo   - psutil         (시스템 정보)
echo   - zxcvbn         (비밀번호 강도 측정)
echo.

:: requirements.txt 로 일괄 설치
if exist "%APP_DIR%\requirements.txt" (
    echo  requirements.txt 로 설치 중...
    %PYTHON_EXE% -m pip install -r "%APP_DIR%\requirements.txt" >> "%LOG_FILE%" 2>&1
    if %errorLevel% equ 0 (
        echo  [OK] 모든 패키지 설치 완료
        echo [OK] requirements.txt 설치 성공 >> "%LOG_FILE%"
        goto :packages_done
    ) else (
        echo  [경고] 일부 패키지 설치 실패 - 개별 설치 시도 중...
        echo [경고] requirements.txt 일부 실패, 개별 시도 >> "%LOG_FILE%"
    )
)

:: 개별 패키지 설치 (requirements 실패 시 fallback)
set "PACKAGES=PyQt6 zstandard pycryptodome argon2-cffi py7zr pyqtgraph rarfile psutil zxcvbn"
for %%p in (%PACKAGES%) do (
    echo  설치 중: %%p
    %PYTHON_EXE% -m pip install %%p --quiet >> "%LOG_FILE%" 2>&1
    if !errorLevel! equ 0 (
        echo   [OK] %%p
        echo [OK] %%p >> "%LOG_FILE%"
    ) else (
        echo   [경고] %%p 설치 실패 (선택적 패키지)
        echo [경고] %%p 설치 실패 >> "%LOG_FILE%"
    )
)

:packages_done
echo.

:: ── 설치 검증 ────────────────────────────────────────────────
echo [5/5] 설치 검증 중...
%PYTHON_EXE% -c "import PyQt6; print('  [OK] PyQt6:', PyQt6.__version__)" 2>&1
if %errorLevel% neq 0 (
    echo  [오류] PyQt6 설치 실패 - 핵심 패키지입니다!
    echo [오류] PyQt6 검증 실패 >> "%LOG_FILE%"
)

%PYTHON_EXE% -c "import zstandard; print('  [OK] zstandard')" 2> nul || echo  [정보] zstandard 미설치 (LZMA2 사용)
%PYTHON_EXE% -c "import Crypto; print('  [OK] pycryptodome')" 2> nul || echo  [정보] pycryptodome 미설치 (내장 암호화 사용)
%PYTHON_EXE% -c "import py7zr; print('  [OK] py7zr')" 2> nul || echo  [정보] py7zr 미설치 (7Z 미지원)
%PYTHON_EXE% -c "import pyqtgraph; print('  [OK] pyqtgraph')" 2> nul || echo  [정보] pyqtgraph 미설치 (기본 그래프 사용)

echo.
echo  ============================================================
echo   ✅ 설치 완료!
echo  ============================================================
echo.
echo  실행 방법:
echo   1. run.bat 더블클릭
echo   2. 또는: %PYTHON_EXE% "%APP_DIR%\main.py"
echo.
echo 설치 완료: %date% %time% >> "%LOG_FILE%"

:: ── 우클릭 메뉴 등록 안내 ────────────────────────────────────
echo.
echo  ============================================================
echo   🖱  Windows 탐색기 우클릭 메뉴 등록
echo  ============================================================
echo.
echo  파일/폴더 우클릭 시 UltraCompressor 메뉴를 추가할 수 있습니다.
echo  (관리자 권한 필요)
echo.
set /p "REG_CHOICE= 지금 등록하시겠습니까? [Y/N] (기본: Y): "
if /i "!REG_CHOICE!"=="" set "REG_CHOICE=Y"
if /i "!REG_CHOICE!"=="Y" (
    echo.
    echo  관리자 권한으로 메뉴 등록 중...
    :: 관리자 권한으로 registry.py 실행
    %PYTHON_EXE% "%APP_DIR%\utils\registry.py" --register
    if !errorLevel! equ 0 (
        echo  [완료] 우클릭 메뉴 등록 성공!
    ) else (
        echo  [안내] 자동 등록 실패.
        echo  register_menu.bat 을 관리자 권한으로 실행하세요.
        :: .reg 파일 생성만
        %PYTHON_EXE% "%APP_DIR%\utils\registry.py" --register --silent > nul 2>&1
        if exist "%APP_DIR%\register_menu.reg" (
            echo  또는 register_menu.reg 를 더블클릭하세요.
        )
    )
) else (
    echo  [건너뜀] 나중에 register_menu.bat 으로 등록할 수 있습니다.
)

echo.
echo  ============================================================
echo   프로그램 시작 중...
echo  ============================================================
echo.
timeout /t 2 /nobreak > nul

:: 프로그램 실행
start "" %PYTHON_EXE% "%APP_DIR%\main.py"

echo  설치 및 실행 완료!
echo  로그: %LOG_FILE%
echo.
pause
endlocal
