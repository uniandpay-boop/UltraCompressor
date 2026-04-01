"""
UltraCompressor v3.0 - Windows 컨텍스트 메뉴 등록 (완전판)

개선 사항
─────────
1. Python 경로 자동 탐지
2. EXE 경로 지원 (UltraCompressor.exe 있으면 EXE 기반 커맨드)
3. UAC 권한 자동 요청
4. Extended 키 없음 → Windows 11 새 메뉴에 바로 표시
5. 반디집 스타일 서브메뉴 (압축하기 / 여기에 풀기 / 폴더 선택 후 풀기)
6. 등록/제거 원클릭
"""

import os
import sys
import subprocess
import tempfile
from pathlib import Path


# ─── Python 실행 경로 자동 탐지 ─────────────────────────────
def find_python() -> str:
    """사용 가능한 Python 실행 경로 탐지 (우선순위 순)"""
    if sys.executable and Path(sys.executable).exists():
        return sys.executable

    for cmd in ("python", "python3", "py"):
        try:
            result = subprocess.run(
                [cmd, "--version"], capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                where = subprocess.run(
                    ["where", cmd] if sys.platform == "win32" else ["which", cmd],
                    capture_output=True, text=True, timeout=5
                )
                if where.returncode == 0:
                    path = where.stdout.strip().splitlines()[0]
                    if Path(path).exists():
                        return path
        except Exception:
            continue

    common_paths = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Python",
        Path("C:/Python313"),
        Path("C:/Python312"),
        Path("C:/Python311"),
        Path("C:/Python310"),
        Path("C:/Python39"),
        Path("C:/Python38"),
    ]
    for base in common_paths:
        if base.exists():
            for exe in base.rglob("python.exe"):
                if exe.exists():
                    return str(exe)

    return "python"


def find_app_dir() -> str:
    """UltraCompressor 설치 디렉토리 자동 탐지"""
    return str(Path(__file__).resolve().parent.parent)


def find_exe(app_dir: str) -> str | None:
    """UltraCompressor.exe 탐지 (있으면 경로, 없으면 None)"""
    candidates = [
        Path(app_dir) / "UltraCompressor.exe",
        Path(app_dir) / "dist" / "UltraCompressor.exe",
        Path(app_dir) / "UltraCompressor_Release" / "UltraCompressor.exe",
    ]
    for p in candidates:
        if p.exists():
            return str(p)
    return None


# ─── 레지스트리 파일 내용 생성 ──────────────────────────────
def _escape(path: str) -> str:
    """레지스트리용 경로 이스케이프 (백슬래시 2중 처리)"""
    return path.replace("\\", "\\\\")


def generate_reg_content(app_dir: str, python_path: str) -> str:
    """
    .reg 파일 내용 생성

    ★ Extended 키를 사용하지 않음 → Windows 11 새 컨텍스트 메뉴에 즉시 표시
    ★ UltraCompressor.exe 가 있으면 exe 커맨드 사용 (더 빠름)
    ★ 없으면 python main.py 방식 사용
    """
    exe_path = find_exe(app_dir)

    if exe_path:
        # ── EXE 모드 커맨드 ────────────────────────────────────
        exe = _escape(exe_path)
        cmd_compress    = f'\\"{exe}\\" --compress \\"%1\\"'
        cmd_extract_here= f'\\"{exe}\\" --extract-here \\"%1\\"'
        cmd_extract_to  = f'\\"{exe}\\" --extract-to \\"%1\\"'
        cmd_open        = f'\\"{exe}\\" \\"%1\\"'
        cmd_compress_dir= f'\\"{exe}\\" --compress \\"%1\\"'
        cmd_open_dir    = f'\\"{exe}\\" \\"%1\\"'
        cmd_open_bg     = f'\\"{exe}\\"'
    else:
        # ── Python 스크립트 모드 커맨드 ───────────────────────
        py   = _escape(python_path)
        main = _escape(str(Path(app_dir) / "main.py"))
        cmd_compress    = f'\\"{py}\\" \\"{main}\\" --compress \\"%1\\"'
        cmd_extract_here= f'\\"{py}\\" \\"{main}\\" --extract-here \\"%1\\"'
        cmd_extract_to  = f'\\"{py}\\" \\"{main}\\" --extract-to \\"%1\\"'
        cmd_open        = f'\\"{py}\\" \\"{main}\\" \\"%1\\"'
        cmd_compress_dir= f'\\"{py}\\" \\"{main}\\" --compress \\"%1\\"'
        cmd_open_dir    = f'\\"{py}\\" \\"{main}\\" \\"%1\\"'
        cmd_open_bg     = f'\\"{py}\\" \\"{main}\\"'

    # 아이콘 경로
    ico = _escape(str(Path(app_dir) / "assets" / "icon.ico"))
    if exe_path:
        icon_value = f'\\"{_escape(exe_path)},0\\"'
    elif Path(app_dir, "assets", "icon.ico").exists():
        icon_value = f'\\"{ico},0\\"'
    else:
        py_esc = _escape(python_path)
        icon_value = f'\\"{py_esc},0\\"'

    # ★ Extended 키가 없으면 Windows 11 첫 번째 컨텍스트 메뉴에 표시됨
    return f"""Windows Registry Editor Version 5.00

; ================================================================
; UltraCompressor v3.0 - Windows 탐색기 우클릭 메뉴
; ★ Extended 키 미사용 → Windows 11 새 메뉴에 바로 표시
; ================================================================

; ── 파일 우클릭 메뉴 ─────────────────────────────────────────
[HKEY_CLASSES_ROOT\\*\\shell\\UltraCompressor]
@="UltraCompressor v3.0"
"MUIVerb"="UltraCompressor v3.0"
"SubCommands"=""
"Icon"={icon_value}

[HKEY_CLASSES_ROOT\\*\\shell\\UltraCompressor\\shell]

[HKEY_CLASSES_ROOT\\*\\shell\\UltraCompressor\\shell\\01_compress]
@="압축하기 (.ultz)"
"Icon"={icon_value}

[HKEY_CLASSES_ROOT\\*\\shell\\UltraCompressor\\shell\\01_compress\\command]
@="{cmd_compress}"

[HKEY_CLASSES_ROOT\\*\\shell\\UltraCompressor\\shell\\02_extract_here]
@="여기에 풀기"
"Icon"={icon_value}

[HKEY_CLASSES_ROOT\\*\\shell\\UltraCompressor\\shell\\02_extract_here\\command]
@="{cmd_extract_here}"

[HKEY_CLASSES_ROOT\\*\\shell\\UltraCompressor\\shell\\03_extract_to]
@="폴더 선택 후 풀기..."
"Icon"={icon_value}

[HKEY_CLASSES_ROOT\\*\\shell\\UltraCompressor\\shell\\03_extract_to\\command]
@="{cmd_extract_to}"

[HKEY_CLASSES_ROOT\\*\\shell\\UltraCompressor\\shell\\04_open_gui]
@="UltraCompressor 열기"
"Icon"={icon_value}

[HKEY_CLASSES_ROOT\\*\\shell\\UltraCompressor\\shell\\04_open_gui\\command]
@="{cmd_open}"

; ── 폴더 우클릭 메뉴 ──────────────────────────────────────────
[HKEY_CLASSES_ROOT\\Directory\\shell\\UltraCompressor]
@="UltraCompressor v3.0"
"MUIVerb"="UltraCompressor v3.0"
"SubCommands"=""
"Icon"={icon_value}

[HKEY_CLASSES_ROOT\\Directory\\shell\\UltraCompressor\\shell]

[HKEY_CLASSES_ROOT\\Directory\\shell\\UltraCompressor\\shell\\01_compress_folder]
@="폴더 압축하기 (.ultz)"
"Icon"={icon_value}

[HKEY_CLASSES_ROOT\\Directory\\shell\\UltraCompressor\\shell\\01_compress_folder\\command]
@="{cmd_compress_dir}"

[HKEY_CLASSES_ROOT\\Directory\\shell\\UltraCompressor\\shell\\02_open_gui]
@="UltraCompressor 열기"
"Icon"={icon_value}

[HKEY_CLASSES_ROOT\\Directory\\shell\\UltraCompressor\\shell\\02_open_gui\\command]
@="{cmd_open_dir}"

; ── 빈 공간 우클릭 메뉴 ───────────────────────────────────────
[HKEY_CLASSES_ROOT\\Directory\\Background\\shell\\UltraCompressor]
@="UltraCompressor v3.0 열기"
"Icon"={icon_value}

[HKEY_CLASSES_ROOT\\Directory\\Background\\shell\\UltraCompressor\\command]
@="{cmd_open_bg}"

"""


def generate_unreg_content() -> str:
    """레지스트리 제거 파일 내용"""
    return """Windows Registry Editor Version 5.00

; UltraCompressor 우클릭 메뉴 완전 제거
[-HKEY_CLASSES_ROOT\\*\\shell\\UltraCompressor]
[-HKEY_CLASSES_ROOT\\Directory\\shell\\UltraCompressor]
[-HKEY_CLASSES_ROOT\\Directory\\Background\\shell\\UltraCompressor]

"""


# ─── UAC 권한 확인 및 상승 ───────────────────────────────────
def is_admin() -> bool:
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def elevate_and_run(script_args: list):
    try:
        import ctypes
        params = " ".join(f'"{a}"' for a in script_args)
        ret = ctypes.windll.shell32.ShellExecuteW(
            None, "runas",
            sys.executable,
            f'"{__file__}" {params}',
            None, 1
        )
        return int(ret) > 32
    except Exception as e:
        print(f"[오류] UAC 상승 실패: {e}")
        return False


# ─── 등록/제거 핵심 함수 ────────────────────────────────────
def register_menu(app_dir: str = None, silent: bool = False) -> tuple:
    """
    우클릭 메뉴 등록
    반환: (success: bool, message: str, reg_path: str)
    """
    app_dir    = app_dir or find_app_dir()
    python_exe = find_python()
    exe_mode   = find_exe(app_dir) is not None

    reg_path = Path(app_dir) / "register_menu.reg"
    content  = generate_reg_content(app_dir, python_exe)

    try:
        reg_path.write_text(content, encoding="utf-16")
    except Exception as e:
        return False, f"레지스트리 파일 생성 실패: {e}", ""

    if not is_admin():
        if silent:
            return False, "관리자 권한 필요", str(reg_path)
        ok = elevate_and_run(["--register"])
        if ok:
            return True, "관리자 권한으로 등록 실행 중...", str(reg_path)
        else:
            return False, (
                "관리자 권한이 필요합니다.\n\n"
                f"register_menu.reg 파일을 생성했습니다:\n{reg_path}\n\n"
                "이 파일을 더블클릭하거나,\n"
                "register_menu.bat을 관리자 권한으로 실행하세요."
            ), str(reg_path)

    try:
        result = subprocess.run(
            ["reg", "import", str(reg_path)],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0:
            mode_str = "EXE 모드" if exe_mode else "Python 스크립트 모드"
            return True, (
                f"✅ 우클릭 메뉴 등록 완료! ({mode_str})\n\n"
                "파일/폴더를 우클릭하면\n"
                "'UltraCompressor v3.0' 메뉴가 나타납니다.\n"
                "(Windows 11: 바로 표시됨)"
            ), str(reg_path)
        else:
            err = result.stderr.strip() or result.stdout.strip()
            return False, f"레지스트리 등록 실패:\n{err}", str(reg_path)
    except FileNotFoundError:
        return False, (
            f"register_menu.reg 파일을 생성했습니다:\n{reg_path}\n\n"
            "이 파일을 더블클릭하여 등록하세요."
        ), str(reg_path)
    except Exception as e:
        return False, f"오류: {e}", str(reg_path)


def unregister_menu(app_dir: str = None, silent: bool = False) -> tuple:
    """
    우클릭 메뉴 제거
    반환: (success: bool, message: str, reg_path: str)
    """
    app_dir  = app_dir or find_app_dir()
    reg_path = Path(app_dir) / "unregister_menu.reg"
    content  = generate_unreg_content()

    try:
        reg_path.write_text(content, encoding="utf-16")
    except Exception as e:
        return False, f"레지스트리 파일 생성 실패: {e}", ""

    if not is_admin():
        if silent:
            return False, "관리자 권한 필요", str(reg_path)
        ok = elevate_and_run(["--unregister"])
        if ok:
            return True, "관리자 권한으로 제거 실행 중...", str(reg_path)
        else:
            return False, (
                "관리자 권한이 필요합니다.\n\n"
                f"unregister_menu.reg 파일을 생성했습니다:\n{reg_path}\n\n"
                "이 파일을 더블클릭하거나,\n"
                "unregister_menu.bat을 관리자 권한으로 실행하세요."
            ), str(reg_path)

    try:
        result = subprocess.run(
            ["reg", "import", str(reg_path)],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0:
            return True, "✅ 우클릭 메뉴 제거 완료!", str(reg_path)
        else:
            err = result.stderr.strip() or result.stdout.strip()
            return False, f"레지스트리 제거 실패:\n{err}", str(reg_path)
    except Exception as e:
        return False, f"오류: {e}", str(reg_path)


# ─── .bat 파일 생성 헬퍼 ────────────────────────────────────
def _write_bat(path: Path, content: str):
    lines = content.replace('\r\n', '\n').replace('\r', '\n').split('\n')
    with open(path, 'w', encoding='mbcs', errors='replace', newline='') as f:
        f.write('\r\n'.join(lines))


def create_reg_bat(app_dir: str) -> str:
    """register_menu.bat 생성"""
    app_dir = app_dir or find_app_dir()
    bat     = Path(app_dir) / "register_menu.bat"
    _write_bat(bat, f"""@echo off
chcp 65001 > nul
title UltraCompressor - 우클릭 메뉴 등록

echo ============================================
echo  UltraCompressor v3.0 - 우클릭 메뉴 등록
echo ============================================
echo.

net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [경고] 관리자 권한이 필요합니다.
    echo 이 파일을 마우스 우클릭 후
    echo "관리자 권한으로 실행" 을 선택하세요.
    echo.
    pause
    exit /b 1
)

set APP_DIR=%~dp0

:: EXE 모드 확인
if exist "%APP_DIR%UltraCompressor.exe" (
    echo [EXE 모드] UltraCompressor.exe 기반으로 등록
) else (
    echo [스크립트 모드] Python 기반으로 등록
)

echo [1/2] 레지스트리 파일 생성 중...
python "%APP_DIR%utils\\registry.py" --register --silent
if %errorLevel% neq 0 (
    py "%APP_DIR%utils\\registry.py" --register --silent
)

echo [2/2] 레지스트리 등록 중...
if exist "%APP_DIR%register_menu.reg" (
    reg import "%APP_DIR%register_menu.reg"
    if %errorLevel% equ 0 (
        echo.
        echo [완료] 우클릭 메뉴 등록 성공!
        echo Windows 11: 우클릭 시 바로 표시됩니다.
    ) else (
        echo [오류] 레지스트리 등록 실패
    )
)
echo.
pause
""")
    return str(bat)


def create_unreg_bat(app_dir: str) -> str:
    """unregister_menu.bat 생성"""
    app_dir = app_dir or find_app_dir()
    bat     = Path(app_dir) / "unregister_menu.bat"
    _write_bat(bat, f"""@echo off
chcp 65001 > nul
title UltraCompressor - 우클릭 메뉴 제거

echo ============================================
echo  UltraCompressor v3.0 - 우클릭 메뉴 제거
echo ============================================
echo.

net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [경고] 관리자 권한이 필요합니다.
    pause & exit /b 1
)

set APP_DIR=%~dp0
echo 레지스트리에서 메뉴 제거 중...
python "%APP_DIR%utils\\registry.py" --unregister --silent
if %errorLevel% neq 0 (
    py "%APP_DIR%utils\\registry.py" --unregister --silent
)

if exist "%APP_DIR%unregister_menu.reg" (
    reg import "%APP_DIR%unregister_menu.reg"
    if %errorLevel% equ 0 (
        echo [완료] 우클릭 메뉴 제거 완료
    ) else (
        echo [오류] 레지스트리 제거 실패
    )
)
echo.
pause
""")
    return str(bat)


# ─── CLI 진입점 ─────────────────────────────────────────────
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="UltraCompressor 우클릭 메뉴 관리")
    parser.add_argument("--register",   action="store_true", help="메뉴 등록")
    parser.add_argument("--unregister", action="store_true", help="메뉴 제거")
    parser.add_argument("--silent",     action="store_true", help="조용한 모드 (UAC 팝업 없음)")
    parser.add_argument("--app-dir",    default=None,        help="앱 디렉토리 경로")
    parser.add_argument("--create-bats",action="store_true", help=".bat 파일 생성")
    args = parser.parse_args()

    app_dir = args.app_dir or find_app_dir()

    if args.create_bats:
        create_reg_bat(app_dir)
        create_unreg_bat(app_dir)
        print("[완료] register_menu.bat / unregister_menu.bat 생성됨")
        sys.exit(0)

    if args.register:
        ok, msg, reg_path = register_menu(app_dir, silent=args.silent)
        print(msg)
        if not ok and reg_path and Path(reg_path).exists() and not args.silent:
            try:
                subprocess.run(["reg", "import", reg_path], check=True)
                print("[완료] 레지스트리 등록 성공")
            except Exception as e:
                print(f"[오류] {e}")
        sys.exit(0 if ok else 1)

    elif args.unregister:
        ok, msg, reg_path = unregister_menu(app_dir, silent=args.silent)
        print(msg)
        if not ok and reg_path and Path(reg_path).exists() and not args.silent:
            try:
                subprocess.run(["reg", "import", reg_path], check=True)
                print("[완료] 레지스트리 제거 성공")
            except Exception as e:
                print(f"[오류] {e}")
        sys.exit(0 if ok else 1)

    else:
        parser.print_help()
