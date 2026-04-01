"""
utils/uninstaller.py
UltraCompressor v3.0 - GUI 언인스톨러

실행 방법:
  python utils/uninstaller.py          # GUI 모드
  UltraCompressor.exe --uninstall      # EXE 에서 호출
  python utils/uninstaller.py --silent # 조용한 제거 (확인 없음)
"""

from __future__ import annotations

import os
import sys
import shutil
import subprocess
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent


# ──────────────────────────────────────────────────────────────
# 코어 제거 함수 (GUI/CLI 공용)
# ──────────────────────────────────────────────────────────────

def remove_registry(silent: bool = False) -> tuple[bool, str]:
    """
    레지스트리에서 우클릭 메뉴 제거
    반환: (success, message)
    """
    try:
        from utils.registry import unregister_menu
        ok, msg, _ = unregister_menu(str(APP_DIR), silent=silent)
        return ok, msg
    except ImportError:
        # registry.py 없으면 직접 reg 명령으로 제거
        reg_content = """Windows Registry Editor Version 5.00

[-HKEY_CLASSES_ROOT\\*\\shell\\UltraCompressor]
[-HKEY_CLASSES_ROOT\\Directory\\shell\\UltraCompressor]
[-HKEY_CLASSES_ROOT\\Directory\\Background\\shell\\UltraCompressor]
"""
        tmp = Path(os.environ.get("TEMP", ".")) / "uc_unreg.reg"
        try:
            tmp.write_text(reg_content, encoding="utf-16")
            r = subprocess.run(["reg", "import", str(tmp)],
                               capture_output=True, timeout=15)
            tmp.unlink(missing_ok=True)
            if r.returncode == 0:
                return True, "✅ 레지스트리 제거 완료"
            else:
                return False, f"레지스트리 제거 실패: {r.stderr.decode(errors='replace')}"
        except Exception as e:
            return False, f"오류: {e}"


def kill_process() -> tuple[bool, str]:
    """실행 중인 UltraCompressor.exe 종료"""
    try:
        import psutil
        killed = []
        for proc in psutil.process_iter(['pid', 'name']):
            if proc.info['name'] and 'ultracompressor' in proc.info['name'].lower():
                try:
                    proc.terminate()
                    killed.append(proc.info['name'])
                except Exception:
                    pass
        if killed:
            return True, f"프로세스 종료: {', '.join(killed)}"
        return True, "실행 중인 프로세스 없음"
    except ImportError:
        # psutil 없으면 taskkill
        try:
            subprocess.run(
                ["taskkill", "/F", "/IM", "UltraCompressor.exe"],
                capture_output=True, timeout=10
            )
        except Exception:
            pass
        return True, "프로세스 종료 시도 완료"


def remove_logs(app_dir: Path) -> tuple[bool, str]:
    """로그 파일 제거"""
    removed = []
    log_files = [
        app_dir / "ultracompressor.log",
        app_dir / "install_log.log",
        app_dir / "build_log.txt",
    ]
    for f in log_files:
        if f.exists():
            try:
                f.unlink()
                removed.append(f.name)
            except Exception as e:
                pass
    if removed:
        return True, f"로그 삭제: {', '.join(removed)}"
    return True, "삭제할 로그 없음"


def remove_pycache(app_dir: Path) -> tuple[bool, str]:
    """__pycache__ 폴더 제거"""
    removed = []
    for cache in app_dir.rglob("__pycache__"):
        try:
            shutil.rmtree(cache)
            removed.append(str(cache.relative_to(app_dir)))
        except Exception:
            pass
    if removed:
        return True, f"캐시 {len(removed)}개 삭제"
    return True, "캐시 없음"


def remove_app_folder(app_dir: Path) -> tuple[bool, str]:
    """앱 폴더 전체 제거 (EXE 자신을 제외)"""
    try:
        exe_self = Path(sys.executable).resolve()
        errors = []
        for item in app_dir.iterdir():
            if item.resolve() == exe_self:
                continue  # 자기 자신은 건너뜀
            try:
                if item.is_dir():
                    shutil.rmtree(item)
                else:
                    item.unlink()
            except Exception as e:
                errors.append(f"{item.name}: {e}")
        if errors:
            return False, "일부 삭제 실패:\n" + "\n".join(errors[:5])
        return True, "✅ 앱 폴더 삭제 완료"
    except Exception as e:
        return False, f"폴더 삭제 오류: {e}"


# ──────────────────────────────────────────────────────────────
# CLI 모드
# ──────────────────────────────────────────────────────────────

def run_silent_uninstall(
    remove_reg: bool = True,
    remove_log: bool = True,
    remove_cache: bool = True,
    remove_folder: bool = False,
) -> int:
    """
    조용한 언인스톨 (UI 없음)
    반환: 0=성공, 1=실패
    """
    print("UltraCompressor v3.0 제거 시작...\n")
    ok_all = True

    if remove_reg:
        ok, msg = remove_registry(silent=True)
        print(f"  레지스트리: {msg}")
        if not ok:
            ok_all = False

    kill_process()

    if remove_log:
        ok, msg = remove_logs(APP_DIR)
        print(f"  로그 파일: {msg}")

    if remove_cache:
        ok, msg = remove_pycache(APP_DIR)
        print(f"  캐시: {msg}")

    if remove_folder:
        ok, msg = remove_app_folder(APP_DIR)
        print(f"  폴더 삭제: {msg}")
        if not ok:
            ok_all = False

    print("\n제거 완료." if ok_all else "\n일부 항목 제거 실패.")
    return 0 if ok_all else 1


# ──────────────────────────────────────────────────────────────
# GUI 모드 (PyQt6)
# ──────────────────────────────────────────────────────────────

def run_gui_uninstall():
    """GUI 언인스톨러 실행"""
    try:
        from PyQt6.QtWidgets import (
            QApplication, QDialog, QVBoxLayout, QHBoxLayout,
            QLabel, QCheckBox, QPushButton, QProgressBar,
            QTextEdit, QGroupBox, QMessageBox, QFrame
        )
        from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
        from PyQt6.QtGui  import QFont, QColor
    except ImportError:
        print("PyQt6 미설치 → CLI 모드로 전환")
        return run_silent_uninstall()

    DARK = """
    QWidget          { background:#0d1117; color:#e6edf3; font-family:'Segoe UI',sans-serif; }
    QDialog          { background:#0d1117; }
    QGroupBox        { border:1px solid #30363d; border-radius:6px; margin-top:8px;
                       padding:8px; font-weight:bold; color:#58a6ff; }
    QGroupBox::title { subcontrol-origin:margin; left:10px; padding:0 4px; }
    QCheckBox        { spacing:6px; }
    QCheckBox::indicator           { width:16px; height:16px; border:1px solid #484f58;
                                     border-radius:3px; background:#161b22; }
    QCheckBox::indicator:checked   { background:#238636; border-color:#238636; }
    QPushButton      { background:#21262d; border:1px solid #30363d; border-radius:6px;
                       padding:6px 16px; font-size:13px; }
    QPushButton:hover  { background:#30363d; border-color:#58a6ff; }
    QPushButton#btn_uninstall { background:#da3633; border-color:#f85149; font-weight:bold; }
    QPushButton#btn_uninstall:hover { background:#f85149; }
    QPushButton#btn_close { background:#238636; border-color:#3fb950; }
    QPushButton#btn_close:hover { background:#2ea043; }
    QProgressBar { border:1px solid #30363d; border-radius:4px; background:#161b22; height:18px; text-align:center; }
    QProgressBar::chunk { background:#da3633; border-radius:3px; }
    QTextEdit { background:#161b22; border:1px solid #30363d; border-radius:4px;
                font-family:'Consolas',monospace; font-size:11px; }
    QLabel#title_label { font-size:20px; font-weight:bold; color:#e6edf3; }
    QLabel#warn_label  { color:#f0883e; font-size:12px; }
    QFrame#sep         { background:#30363d; }
    """

    class UninstallWorker(QThread):
        log     = pyqtSignal(str)
        progress = pyqtSignal(int, str)
        finished = pyqtSignal(bool)

        def __init__(self, options: dict):
            super().__init__()
            self.options = options

        def run(self):
            ok_all = True
            steps = []
            if self.options.get("reg"):     steps.append(("레지스트리 제거", self._do_reg))
            if self.options.get("process"): steps.append(("프로세스 종료",   self._do_kill))
            if self.options.get("log"):     steps.append(("로그 파일 삭제",  self._do_log))
            if self.options.get("cache"):   steps.append(("캐시 삭제",       self._do_cache))
            if self.options.get("folder"):  steps.append(("앱 폴더 삭제",    self._do_folder))

            total = max(len(steps), 1)
            for i, (name, fn) in enumerate(steps):
                self.progress.emit(int(i / total * 100), name + " 중...")
                ok, msg = fn()
                icon = "✅" if ok else "⚠️"
                self.log.emit(f"{icon} {name}: {msg}")
                if not ok:
                    ok_all = False
                QThread.msleep(200)

            self.progress.emit(100, "완료")
            self.finished.emit(ok_all)

        def _do_reg(self):     return remove_registry(silent=True)
        def _do_kill(self):    return kill_process()
        def _do_log(self):     return remove_logs(APP_DIR)
        def _do_cache(self):   return remove_pycache(APP_DIR)
        def _do_folder(self):  return remove_app_folder(APP_DIR)

    # ── GUI 다이얼로그 ──────────────────────────────────────────
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyleSheet(DARK)

    dlg = QDialog()
    dlg.setWindowTitle("UltraCompressor v3.0 - 언인스톨")
    dlg.setMinimumWidth(520)
    dlg.setMinimumHeight(560)
    dlg.setWindowFlag(Qt.WindowType.WindowContextHelpButtonHint, False)

    root = QVBoxLayout(dlg)
    root.setSpacing(12)
    root.setContentsMargins(20, 20, 20, 20)

    # 타이틀
    title = QLabel("⚡ UltraCompressor v3.0 제거")
    title.setObjectName("title_label")
    root.addWidget(title)

    # 경고 메시지
    warn = QLabel(f"설치 경로:  {APP_DIR}")
    warn.setObjectName("warn_label")
    warn.setWordWrap(True)
    root.addWidget(warn)

    sep = QFrame()
    sep.setObjectName("sep")
    sep.setFrameShape(QFrame.Shape.HLine)
    sep.setFixedHeight(1)
    root.addWidget(sep)

    # 제거 옵션 그룹
    grp = QGroupBox("제거 항목 선택")
    grp_lay = QVBoxLayout(grp)

    cb_reg    = QCheckBox("🖱  Windows 탐색기 우클릭 메뉴 제거  (권장)")
    cb_proc   = QCheckBox("⛔  실행 중인 UltraCompressor 프로세스 종료")
    cb_log    = QCheckBox("📄  로그 파일 삭제  (ultracompressor.log 등)")
    cb_cache  = QCheckBox("🗑  Python 캐시 삭제  (__pycache__)")
    cb_folder = QCheckBox("⚠️  프로그램 폴더 전체 삭제  (복구 불가)")

    cb_reg.setChecked(True)
    cb_proc.setChecked(True)
    cb_log.setChecked(True)
    cb_cache.setChecked(True)
    cb_folder.setChecked(False)   # 폴더 삭제는 기본 OFF

    # 폴더 삭제 체크 시 경고 색 강조
    def _folder_warn(state):
        color = "#f85149" if state else "#e6edf3"
        cb_folder.setStyleSheet(f"color:{color}; font-weight:{'bold' if state else 'normal'};")
    cb_folder.stateChanged.connect(_folder_warn)

    for cb in (cb_reg, cb_proc, cb_log, cb_cache, cb_folder):
        grp_lay.addWidget(cb)
    root.addWidget(grp)

    # 진행 바
    progress = QProgressBar()
    progress.setValue(0)
    progress.setFormat("대기 중")
    progress.setVisible(False)
    root.addWidget(progress)

    # 로그 출력
    log_box = QTextEdit()
    log_box.setReadOnly(True)
    log_box.setPlaceholderText("제거 로그가 여기에 표시됩니다.")
    log_box.setMinimumHeight(120)
    root.addWidget(log_box)

    # 버튼
    btn_row = QHBoxLayout()
    btn_uninstall = QPushButton("🗑  제거 시작")
    btn_uninstall.setObjectName("btn_uninstall")
    btn_uninstall.setMinimumHeight(38)
    btn_close     = QPushButton("닫기")
    btn_close.setObjectName("btn_close")
    btn_close.setMinimumHeight(38)
    btn_row.addWidget(btn_uninstall)
    btn_row.addWidget(btn_close)
    root.addLayout(btn_row)

    btn_close.clicked.connect(dlg.accept)

    def start_uninstall():
        # 폴더 삭제 선택 시 최종 경고
        if cb_folder.isChecked():
            reply = QMessageBox.warning(
                dlg, "경고",
                f"프로그램 폴더를 완전히 삭제합니다:\n{APP_DIR}\n\n"
                "이 작업은 취소할 수 없습니다.\n계속하시겠습니까?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

        options = {
            "reg":     cb_reg.isChecked(),
            "process": cb_proc.isChecked(),
            "log":     cb_log.isChecked(),
            "cache":   cb_cache.isChecked(),
            "folder":  cb_folder.isChecked(),
        }

        # UI 잠금
        btn_uninstall.setEnabled(False)
        for cb in (cb_reg, cb_proc, cb_log, cb_cache, cb_folder):
            cb.setEnabled(False)
        progress.setVisible(True)
        log_box.clear()

        worker = UninstallWorker(options)

        def on_log(msg):
            log_box.append(msg)

        def on_progress(pct, label):
            progress.setValue(pct)
            progress.setFormat(f"{label}  {pct}%")

        def on_finished(ok):
            progress.setValue(100)
            progress.setFormat("완료")
            btn_close.setEnabled(True)
            if ok:
                log_box.append("\n✅ 모든 제거 작업이 완료되었습니다.")
                QMessageBox.information(dlg, "완료", "UltraCompressor v3.0 제거 완료!")
            else:
                log_box.append("\n⚠️ 일부 작업이 실패했습니다. 로그를 확인하세요.")
                QMessageBox.warning(dlg, "경고", "일부 제거 작업이 완료되지 않았습니다.")

        worker.log.connect(on_log)
        worker.progress.connect(on_progress)
        worker.finished.connect(on_finished)
        worker.start()

        # worker 참조 유지
        dlg._worker = worker

    btn_uninstall.clicked.connect(start_uninstall)

    dlg.exec()
    return 0


# ──────────────────────────────────────────────────────────────
# 진입점
# ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="UltraCompressor 언인스톨러")
    parser.add_argument("--silent",          action="store_true", help="GUI 없이 조용히 제거")
    parser.add_argument("--remove-reg",      action="store_true", default=True,  help="레지스트리 제거")
    parser.add_argument("--no-remove-reg",   action="store_true", help="레지스트리 제거 건너뜀")
    parser.add_argument("--remove-folder",   action="store_true", default=False, help="폴더 전체 삭제")
    args = parser.parse_args()

    remove_reg_flag = not args.no_remove_reg

    if args.silent:
        sys.exit(run_silent_uninstall(
            remove_reg=remove_reg_flag,
            remove_folder=args.remove_folder,
        ))
    else:
        sys.exit(run_gui_uninstall())
