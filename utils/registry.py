"""
UltraCompressor v3.0 - Windows 컨텍스트 메뉴 등록
레지스트리를 통한 우클릭 메뉴 통합
"""

import os
import sys
from pathlib import Path


def get_app_path() -> str:
    """현재 실행 중인 Python 스크립트 경로"""
    if getattr(sys, 'frozen', False):
        return sys.executable
    # run.bat 경로
    script_dir = Path(__file__).resolve().parent.parent
    return str(script_dir / "run.bat")


def generate_reg_content(app_dir: str) -> str:
    """레지스트리 파일 내용 생성"""
    python_path = sys.executable.replace('\\', '\\\\')
    run_bat     = str(Path(app_dir) / "run.bat").replace('\\', '\\\\')
    main_py     = str(Path(app_dir) / "main.py").replace('\\', '\\\\')

    return f"""Windows Registry Editor Version 5.00

; ─── 파일 우클릭 메뉴 ───────────────────────────────────────
[HKEY_CLASSES_ROOT\\*\\shell\\UltraCompressor]
@="UltraCompressor"
"Icon"="{python_path},0"
"MUIVerb"="UltraCompressor"
"SubCommands"=""

; 압축하기
[HKEY_CLASSES_ROOT\\*\\shell\\UltraCompressor\\shell\\01_compress]
@="압축하기"
"Icon"="{python_path},0"

[HKEY_CLASSES_ROOT\\*\\shell\\UltraCompressor\\shell\\01_compress\\command]
@="\\"{python_path}\\" \\"{main_py}\\" --compress \\"%1\\""

; 여기에 풀기
[HKEY_CLASSES_ROOT\\*\\shell\\UltraCompressor\\shell\\02_extract_here]
@="여기에 풀기"
"Icon"="{python_path},0"

[HKEY_CLASSES_ROOT\\*\\shell\\UltraCompressor\\shell\\02_extract_here\\command]
@="\\"{python_path}\\" \\"{main_py}\\" --extract-here \\"%1\\""

; 폴더에 풀기
[HKEY_CLASSES_ROOT\\*\\shell\\UltraCompressor\\shell\\03_extract_to]
@="폴더에 풀기..."
"Icon"="{python_path},0"

[HKEY_CLASSES_ROOT\\*\\shell\\UltraCompressor\\shell\\03_extract_to\\command]
@="\\"{python_path}\\" \\"{main_py}\\" --extract-to \\"%1\\""

; ─── 폴더 우클릭 메뉴 ──────────────────────────────────────
[HKEY_CLASSES_ROOT\\Directory\\shell\\UltraCompressor]
@="UltraCompressor"
"MUIVerb"="UltraCompressor"
"SubCommands"=""

[HKEY_CLASSES_ROOT\\Directory\\shell\\UltraCompressor\\shell\\01_compress_folder]
@="폴더 압축하기"

[HKEY_CLASSES_ROOT\\Directory\\shell\\UltraCompressor\\shell\\01_compress_folder\\command]
@="\\"{python_path}\\" \\"{main_py}\\" --compress \\"%1\\""

; ─── 배경 우클릭 메뉴 ──────────────────────────────────────
[HKEY_CLASSES_ROOT\\Directory\\Background\\shell\\UltraCompressor]
@="UltraCompressor 열기"

[HKEY_CLASSES_ROOT\\Directory\\Background\\shell\\UltraCompressor\\command]
@="\\"{python_path}\\" \\"{main_py}\\""

"""


def generate_unreg_content() -> str:
    """레지스트리 제거 파일 내용"""
    return """Windows Registry Editor Version 5.00

[-HKEY_CLASSES_ROOT\\*\\shell\\UltraCompressor]
[-HKEY_CLASSES_ROOT\\Directory\\shell\\UltraCompressor]
[-HKEY_CLASSES_ROOT\\Directory\\Background\\shell\\UltraCompressor]

"""


def create_reg_files(app_dir: str) -> tuple:
    """
    register_menu.reg, unregister_menu.reg 파일 생성

    반환: (register_path, unregister_path)
    """
    reg_content   = generate_reg_content(app_dir)
    unreg_content = generate_unreg_content()

    reg_path   = Path(app_dir) / "register_menu.reg"
    unreg_path = Path(app_dir) / "unregister_menu.reg"

    reg_path.write_text(reg_content, encoding='utf-16')
    unreg_path.write_text(unreg_content, encoding='utf-16')

    return str(reg_path), str(unreg_path)


def create_reg_bat(app_dir: str) -> str:
    """register_menu.bat 배치 파일 생성"""
    reg_bat = Path(app_dir) / "register_menu.bat"
    content = f"""@echo off
echo UltraCompressor - Windows 탐색기 메뉴 등록
echo.
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [오류] 관리자 권한이 필요합니다.
    echo 이 파일을 마우스 우클릭 후 "관리자 권한으로 실행" 하세요.
    pause
    exit /b 1
)
set APP_DIR=%~dp0
python "{app_dir}\\utils\\registry.py" --register
echo.
echo [완료] 탐색기 우클릭 메뉴가 등록되었습니다.
echo 파일을 우클릭하면 UltraCompressor 메뉴가 나타납니다.
pause
"""
    reg_bat.write_text(content, encoding='mbcs', errors='replace')
    # CRLF 변환
    with open(reg_bat, 'rb') as f:
        data = f.read()
    data = data.replace(b'\n', b'\r\n').replace(b'\r\r\n', b'\r\n')
    with open(reg_bat, 'wb') as f:
        f.write(data)
    return str(reg_bat)


def create_unreg_bat(app_dir: str) -> str:
    """unregister_menu.bat 배치 파일 생성"""
    unreg_bat = Path(app_dir) / "unregister_menu.bat"
    content = f"""@echo off
echo UltraCompressor - Windows 탐색기 메뉴 제거
echo.
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [오류] 관리자 권한이 필요합니다.
    pause
    exit /b 1
)
python "{app_dir}\\utils\\registry.py" --unregister
echo.
echo [완료] 탐색기 우클릭 메뉴가 제거되었습니다.
pause
"""
    unreg_bat.write_text(content, encoding='mbcs', errors='replace')
    with open(unreg_bat, 'rb') as f:
        data = f.read()
    data = data.replace(b'\n', b'\r\n').replace(b'\r\r\n', b'\r\n')
    with open(unreg_bat, 'wb') as f:
        f.write(data)
    return str(unreg_bat)


# CLI 실행 지원
if __name__ == "__main__":
    import subprocess
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--register",   action="store_true")
    parser.add_argument("--unregister", action="store_true")
    args = parser.parse_args()

    app_dir = str(Path(__file__).resolve().parent.parent)

    if args.register:
        reg_path, _ = create_reg_files(app_dir)
        subprocess.run(["reg", "import", reg_path], check=True)
        print("[완료] 메뉴 등록 성공")

    elif args.unregister:
        _, unreg_path = create_reg_files(app_dir)
        subprocess.run(["reg", "import", unreg_path], check=True)
        print("[완료] 메뉴 제거 성공")
