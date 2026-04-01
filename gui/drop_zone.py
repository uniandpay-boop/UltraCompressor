"""
UltraCompressor v3.0 - 드래그앤드롭 존
파일/폴더 드래그앤드롭 완전 지원
"""

from pathlib import Path
from typing import List

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QFrame
from PyQt6.QtCore import Qt, pyqtSignal, QMimeData
from PyQt6.QtGui import QDragEnterEvent, QDragLeaveEvent, QDropEvent, QFont, QColor


class DropZoneWidget(QFrame):
    """
    파일 드래그앤드롭 존
    시그널: files_dropped(List[str])
    """
    files_dropped = pyqtSignal(list)

    STYLE_NORMAL = """
        QFrame {
            background-color: #161b22;
            border: 2px dashed #30363d;
            border-radius: 12px;
        }
    """
    STYLE_HOVER = """
        QFrame {
            background-color: #1c2440;
            border: 2px dashed #58a6ff;
            border-radius: 12px;
        }
    """
    STYLE_ACTIVE = """
        QFrame {
            background-color: #0f2027;
            border: 2px solid #3fb950;
            border-radius: 12px;
        }
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setMinimumHeight(120)
        self._build_ui()
        self._set_style("normal")

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setContentsMargins(20, 20, 20, 20)

        self.icon_label = QLabel("📁")
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_label.setStyleSheet("font-size: 32px; border: none; background: transparent;")
        layout.addWidget(self.icon_label)

        self.main_label = QLabel("파일 또는 폴더를 여기에 드래그하세요")
        self.main_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.main_label.setStyleSheet("""
            color: #8b949e;
            font-size: 14px;
            font-weight: bold;
            border: none;
            background: transparent;
        """)
        layout.addWidget(self.main_label)

        self.sub_label = QLabel("ZIP · 7Z · RAR · TAR · GZ · BZ2 · XZ · ZSTD · ALZ · EGG · ULTZ")
        self.sub_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sub_label.setStyleSheet("""
            color: #484f58;
            font-size: 11px;
            border: none;
            background: transparent;
        """)
        layout.addWidget(self.sub_label)

    def _set_style(self, state: str):
        if state == "hover":
            self.setStyleSheet(self.STYLE_HOVER)
            self.main_label.setStyleSheet("""
                color: #58a6ff; font-size: 14px; font-weight: bold;
                border: none; background: transparent;
            """)
            self.icon_label.setText("📂")
        elif state == "active":
            self.setStyleSheet(self.STYLE_ACTIVE)
            self.main_label.setText("파일 놓기!")
            self.main_label.setStyleSheet("""
                color: #3fb950; font-size: 14px; font-weight: bold;
                border: none; background: transparent;
            """)
            self.icon_label.setText("✅")
        else:
            self.setStyleSheet(self.STYLE_NORMAL)
            self.main_label.setText("파일 또는 폴더를 여기에 드래그하세요")
            self.main_label.setStyleSheet("""
                color: #8b949e; font-size: 14px; font-weight: bold;
                border: none; background: transparent;
            """)
            self.icon_label.setText("📁")

    def set_files(self, paths: List[str]):
        """파일 목록 표시 업데이트"""
        count = len(paths)
        if count == 0:
            self._set_style("normal")
            return
        elif count == 1:
            name = Path(paths[0]).name
            self.main_label.setText(f"📄 {name}")
        else:
            self.main_label.setText(f"📦 {count}개 파일/폴더 선택됨")
        self.main_label.setStyleSheet("""
            color: #3fb950; font-size: 13px; font-weight: bold;
            border: none; background: transparent;
        """)
        self.icon_label.setText("✅")

    # ─── 드래그앤드롭 이벤트 ─────────────────────────────────
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self._set_style("hover")
        else:
            event.ignore()

    def dragLeaveEvent(self, event: QDragLeaveEvent):
        self._set_style("normal")

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self._set_style("active")

    def dropEvent(self, event: QDropEvent):
        mime: QMimeData = event.mimeData()
        if mime.hasUrls():
            paths = []
            for url in mime.urls():
                path = url.toLocalFile()
                if path:
                    paths.append(path)
            if paths:
                self.set_files(paths)
                self.files_dropped.emit(paths)
            event.acceptProposedAction()
        else:
            event.ignore()
        self._set_style("normal")

    def mousePressEvent(self, event):
        """클릭 시 파일 선택 다이얼로그"""
        from PyQt6.QtWidgets import QFileDialog
        paths, _ = QFileDialog.getOpenFileNames(
            self, "파일 선택",
            filter=(
                "압축 파일 (*.zip *.7z *.rar *.tar *.gz *.bz2 *.xz *.zst *.ultz *.alz *.egg);;"
                "모든 파일 (*.*)"
            )
        )
        if paths:
            self.set_files(paths)
            self.files_dropped.emit(paths)
