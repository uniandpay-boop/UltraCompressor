"""
UltraCompressor v3.0 - 메인 진입점
최고성능 압축 프로그램

실행: python main.py [options]
GUI:  python main.py
CLI:  python main.py --compress file.txt --algo zstd --level 22
"""

import os
import sys
import logging
import argparse
from pathlib import Path

# ── 경로 설정 (공백/특수문자 포함 경로 대응) ────────────────
APP_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(APP_DIR))

# ── 로깅 설정 ────────────────────────────────────────────────
log_file = APP_DIR / "ultracompressor.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(str(log_file), encoding='utf-8'),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger("UltraCompressor")

MIN_PYTHON = (3, 8)


def check_python():
    if sys.version_info < MIN_PYTHON:
        print(f"[오류] Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+ 필요 "
              f"(현재: {sys.version})")
        sys.exit(1)


def check_pyqt6():
    try:
        import PyQt6
        return True
    except ImportError:
        return False


def show_install_error():
    msg = (
        "PyQt6가 설치되지 않았습니다.\n\n"
        "install.bat을 실행하여 의존성을 설치하세요.\n\n"
        "또는 수동으로:\n"
        "  pip install PyQt6 zstandard pycryptodome py7zr pyqtgraph "
        "psutil rarfile lz4 numpy argon2-cffi reedsolo zxcvbn wsgidav"
    )
    try:
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("설치 필요", msg)
        root.destroy()
    except Exception:
        print(f"[오류] {msg}")
    sys.exit(1)


def run_gui(extra_paths=None):
    """GUI 모드 실행"""
    from PyQt6.QtWidgets import QApplication, QSplashScreen, QLabel, QMessageBox
    from PyQt6.QtCore    import Qt, QTimer
    from PyQt6.QtGui     import QPixmap, QPainter, QColor, QFont, QLinearGradient

    app = QApplication(sys.argv)
    app.setApplicationName("UltraCompressor")
    app.setApplicationVersion("3.0")
    app.setOrganizationName("UltraCompressor")

    # 고DPI 설정
    try:
        from PyQt6.QtCore import Qt as Qt2
        app.setAttribute(Qt2.ApplicationAttribute.AA_UseHighDpiPixmaps)
    except AttributeError:
        pass

    # ── 스플래시 스크린 ───────────────────────────────────────
    splash_pix = QPixmap(520, 300)
    splash_pix.fill(QColor("#0d1117"))

    painter = QPainter(splash_pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # 그라디언트 배경
    grad = QLinearGradient(0, 0, 520, 300)
    grad.setColorAt(0.0, QColor("#0d1117"))
    grad.setColorAt(0.5, QColor("#1c2128"))
    grad.setColorAt(1.0, QColor("#0d1117"))
    painter.fillRect(0, 0, 520, 300, grad)

    # 테두리
    from PyQt6.QtGui import QPen
    painter.setPen(QPen(QColor("#30363d"), 2))
    painter.drawRoundedRect(1, 1, 518, 298, 12, 12)

    # 타이틀
    font = QFont("Segoe UI", 28, QFont.Weight.Bold)
    painter.setFont(font)
    painter.setPen(QColor("#e6edf3"))
    painter.drawText(0, 80, 520, 60, Qt.AlignmentFlag.AlignCenter,
                     "⚡ UltraCompressor")

    font2 = QFont("Segoe UI", 13)
    painter.setFont(font2)
    painter.setPen(QColor("#58a6ff"))
    painter.drawText(0, 130, 520, 40, Qt.AlignmentFlag.AlignCenter,
                     "v3.0  최고성능 압축 프로그램")

    font3 = QFont("Segoe UI", 10)
    painter.setFont(font3)
    painter.setPen(QColor("#484f58"))
    painter.drawText(0, 180, 520, 30, Qt.AlignmentFlag.AlignCenter,
                     "Zstd Lv.22  ·  LZMA2 Ultra  ·  AES-256  ·  멀티코어")

    painter.setPen(QColor("#3fb950"))
    painter.drawText(0, 240, 520, 30, Qt.AlignmentFlag.AlignCenter,
                     "불러오는 중...")
    painter.end()

    splash = QSplashScreen(splash_pix,
                           Qt.WindowType.WindowStaysOnTopHint)
    splash.show()
    app.processEvents()

    # ── 메인 윈도우 로드 ──────────────────────────────────────
    try:
        from gui.main_window import UltraCompressorWindow
        window = UltraCompressorWindow()
    except Exception as e:
        splash.close()
        logger.exception("메인 윈도우 생성 실패")
        QMessageBox.critical(
            None, "오류",
            f"프로그램 시작 실패:\n{e}\n\n"
            f"install.bat을 다시 실행하거나 로그를 확인하세요:\n{log_file}"
        )
        sys.exit(1)

    # 스플래시 닫기 + 메인 윈도우 표시
    QTimer.singleShot(1500, lambda: (splash.close(), window.show()))

    # CLI에서 전달된 파일 처리
    if extra_paths:
        QTimer.singleShot(1600, lambda: window.open_files_from_args(extra_paths))

    return app.exec()


def main():
    check_python()

    # ── 특수 플래그 (CLI보다 먼저 처리) ───────────────────────
    args_lower = [a.lower() for a in sys.argv[1:]]

    # --uninstall : GUI 언인스톨러 실행
    if "--uninstall" in args_lower:
        try:
            from utils.uninstaller import run_gui_uninstall, run_silent_uninstall
            silent = "--silent" in args_lower
            if silent:
                sys.exit(run_silent_uninstall())
            else:
                sys.exit(run_gui_uninstall())
        except Exception as e:
            print(f"[오류] 언인스톨러 실행 실패: {e}")
            sys.exit(1)

    # --register-menu : 우클릭 메뉴 등록 (주로 EXE 모드에서 install_exe.bat 호출)
    if "--register-menu" in args_lower:
        try:
            from utils.registry import register_menu
            ok, msg, _ = register_menu()
            print(msg)
            sys.exit(0 if ok else 1)
        except Exception as e:
            print(f"[오류] 메뉴 등록 실패: {e}")
            sys.exit(1)

    # --unregister-menu : 우클릭 메뉴 제거
    if "--unregister-menu" in args_lower:
        try:
            from utils.registry import unregister_menu
            ok, msg, _ = unregister_menu()
            print(msg)
            sys.exit(0 if ok else 1)
        except Exception as e:
            print(f"[오류] 메뉴 제거 실패: {e}")
            sys.exit(1)

    # ── CLI 처리 ──────────────────────────────────────────────
    if len(sys.argv) > 1:
        # CLI 플래그가 있으면 CLI 모드
        from utils.cli import parse_and_run
        exit_code = parse_and_run()
        if exit_code is not None:
            sys.exit(exit_code)
        # exit_code가 None이면 GUI 모드로 계속

    # ── GUI 모드 ──────────────────────────────────────────────
    if not check_pyqt6():
        show_install_error()

    # sys.argv에 파일 경로가 있으면 전달
    extra_paths = []
    for arg in sys.argv[1:]:
        p = Path(arg)
        if p.exists() and not arg.startswith("-"):
            extra_paths.append(str(p.resolve()))

    sys.exit(run_gui(extra_paths=extra_paths or None))


if __name__ == "__main__":
    main()
