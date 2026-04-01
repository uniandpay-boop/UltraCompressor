"""
UltraCompressor v3.0 - 압축 파일 내부 미리보기 다이얼로그
선택적 추출 지원 (체크박스)
"""

from pathlib import Path
from typing import List, Optional

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTreeWidget, QTreeWidgetItem,
    QPushButton, QLabel, QLineEdit, QProgressBar, QMessageBox,
    QFileDialog, QFrame, QHeaderView, QAbstractItemView,
    QCheckBox, QSplitter, QTextEdit,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize
from PyQt6.QtGui import QFont, QColor, QIcon


DARK_STYLE = """
QDialog {
    background-color: #0d1117;
    color: #e6edf3;
}
QTreeWidget {
    background-color: #161b22;
    border: 1px solid #30363d;
    border-radius: 6px;
    color: #e6edf3;
    font-size: 12px;
}
QTreeWidget::item:selected {
    background-color: #1c2440;
}
QTreeWidget::item:hover {
    background-color: #21262d;
}
QHeaderView::section {
    background-color: #21262d;
    color: #8b949e;
    padding: 4px 8px;
    border: none;
    border-bottom: 1px solid #30363d;
    font-size: 11px;
}
QPushButton {
    background-color: #238636;
    color: #e6edf3;
    border: none;
    border-radius: 6px;
    padding: 8px 16px;
    font-size: 12px;
    font-weight: bold;
}
QPushButton:hover { background-color: #2ea043; }
QPushButton:disabled { background-color: #21262d; color: #484f58; }
QPushButton#cancel_btn {
    background-color: #21262d;
    border: 1px solid #30363d;
    color: #8b949e;
}
QPushButton#cancel_btn:hover {
    background-color: #30363d;
    color: #e6edf3;
}
QLineEdit {
    background-color: #21262d;
    border: 1px solid #30363d;
    border-radius: 6px;
    padding: 6px 10px;
    color: #e6edf3;
    font-size: 12px;
}
QLabel { color: #8b949e; font-size: 12px; }
QProgressBar {
    background-color: #21262d;
    border: none;
    border-radius: 3px;
    height: 6px;
}
QProgressBar::chunk {
    background-color: #238636;
    border-radius: 3px;
}
"""


class ArchivePreviewDialog(QDialog):
    """
    압축 파일 내용 미리보기 + 선택적 추출
    """

    def __init__(self, archive_path: str, password: Optional[bytes] = None,
                 parent=None):
        super().__init__(parent)
        self.archive_path = archive_path
        self.password     = password
        self._info        = None
        self._all_items: List[QTreeWidgetItem] = []

        self.setWindowTitle(f"📦 {Path(archive_path).name} - 내용 보기")
        self.setMinimumSize(720, 500)
        self.setStyleSheet(DARK_STYLE)
        self._build_ui()
        self._load_archive()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # 상단 정보
        info_row = QHBoxLayout()
        self.archive_label = QLabel(f"📦 {Path(self.archive_path).name}")
        self.archive_label.setStyleSheet(
            "color: #e6edf3; font-size: 14px; font-weight: bold;"
        )
        info_row.addWidget(self.archive_label)
        info_row.addStretch()
        self.file_count_label = QLabel("로딩 중...")
        info_row.addWidget(self.file_count_label)
        layout.addLayout(info_row)

        # 검색
        search_row = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍 파일명 검색...")
        self.search_edit.textChanged.connect(self._filter)
        search_row.addWidget(self.search_edit)

        self.check_all_btn = QPushButton("전체 선택")
        self.check_all_btn.setFixedWidth(90)
        self.check_all_btn.setObjectName("cancel_btn")
        self.check_all_btn.clicked.connect(self._check_all)
        search_row.addWidget(self.check_all_btn)

        self.uncheck_btn = QPushButton("전체 해제")
        self.uncheck_btn.setFixedWidth(90)
        self.uncheck_btn.setObjectName("cancel_btn")
        self.uncheck_btn.clicked.connect(self._uncheck_all)
        search_row.addWidget(self.uncheck_btn)
        layout.addLayout(search_row)

        # 파일 트리
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["파일명", "크기", "상태"])
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tree.header().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.header().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        layout.addWidget(self.tree)

        # 진행 바
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        layout.addWidget(self.progress)

        # 상태 레이블
        self.status_label = QLabel("")
        layout.addWidget(self.status_label)

        # 버튼
        btn_row = QHBoxLayout()

        self.extract_selected_btn = QPushButton("✅ 선택 항목 추출")
        self.extract_selected_btn.clicked.connect(self._extract_selected)

        self.extract_all_btn = QPushButton("📦 전체 추출")
        self.extract_all_btn.clicked.connect(self._extract_all)

        self.cancel_btn = QPushButton("닫기")
        self.cancel_btn.setObjectName("cancel_btn")
        self.cancel_btn.clicked.connect(self.reject)

        btn_row.addWidget(self.extract_selected_btn)
        btn_row.addWidget(self.extract_all_btn)
        btn_row.addStretch()
        btn_row.addWidget(self.cancel_btn)
        layout.addLayout(btn_row)

    def _load_archive(self):
        try:
            from core.extractor import MultiFormatExtractor
            ext  = MultiFormatExtractor()
            info = ext.list_archive(self.archive_path, self.password)
            self._info = info
            self._populate_tree(info.entries)
            self.file_count_label.setText(
                f"{info.file_count}개 파일 · "
                f"총 {info.total_size / (1024**2):.1f} MB"
            )
        except Exception as e:
            self.status_label.setText(f"❌ 오류: {e}")

    def _populate_tree(self, entries: list):
        self.tree.clear()
        self._all_items.clear()

        for entry in entries:
            name    = entry.get("name", "")
            size    = entry.get("size", 0)
            is_dir  = entry.get("is_dir", False)
            enc     = entry.get("encrypted", False)

            item = QTreeWidgetItem([
                name,
                _fmt_size(size) if not is_dir else "폴더",
                "🔒" if enc else "✓",
            ])
            item.setData(0, Qt.ItemDataRole.UserRole, name)
            item.setCheckState(0, Qt.CheckState.Checked)

            if is_dir:
                item.setForeground(0, QColor("#58a6ff"))
                item.setForeground(1, QColor("#484f58"))
            elif enc:
                item.setForeground(2, QColor("#d29922"))

            self.tree.addTopLevelItem(item)
            self._all_items.append(item)

    def _filter(self, text: str):
        for item in self._all_items:
            name = item.data(0, Qt.ItemDataRole.UserRole) or ""
            item.setHidden(text.lower() not in name.lower())

    def _check_all(self):
        for item in self._all_items:
            item.setCheckState(0, Qt.CheckState.Checked)

    def _uncheck_all(self):
        for item in self._all_items:
            item.setCheckState(0, Qt.CheckState.Unchecked)

    def _get_checked_files(self) -> List[str]:
        return [
            item.data(0, Qt.ItemDataRole.UserRole)
            for item in self._all_items
            if item.checkState(0) == Qt.CheckState.Checked
            and not item.isHidden()
        ]

    def _extract_selected(self):
        selected = self._get_checked_files()
        if not selected:
            QMessageBox.warning(self, "알림", "추출할 파일을 선택하세요")
            return
        self._do_extract(selected)

    def _extract_all(self):
        self._do_extract(None)

    def _do_extract(self, selected: Optional[List[str]]):
        out_dir = QFileDialog.getExistingDirectory(
            self, "추출 폴더 선택"
        )
        if not out_dir:
            return

        self.progress.setVisible(True)
        self.progress.setRange(0, 0)  # indeterminate
        self.status_label.setText("압축 해제 중...")

        self._extract_thread = _ExtractThread(
            self.archive_path, out_dir, self.password, selected
        )
        self._extract_thread.done.connect(self._on_extract_done)
        self._extract_thread.start()

    def _on_extract_done(self, success: bool, message: str):
        self.progress.setVisible(False)
        if success:
            self.status_label.setText(f"✅ {message}")
            QMessageBox.information(self, "완료", message)
        else:
            self.status_label.setText(f"❌ {message}")
            QMessageBox.critical(self, "오류", message)


class _ExtractThread(QThread):
    done = pyqtSignal(bool, str)

    def __init__(self, archive_path, output_dir, password, selected):
        super().__init__()
        self.archive_path = archive_path
        self.output_dir   = output_dir
        self.password     = password
        self.selected     = selected

    def run(self):
        try:
            from core.extractor import MultiFormatExtractor
            ext    = MultiFormatExtractor()
            result = ext.extract(
                self.archive_path, self.output_dir,
                password=self.password,
                selected_files=self.selected,
            )
            if result.success:
                self.done.emit(True,
                    f"추출 완료: {result.file_count}개 파일 → {self.output_dir}")
            else:
                self.done.emit(False, result.error or "알 수 없는 오류")
        except Exception as e:
            self.done.emit(False, str(e))


def _fmt_size(n: int) -> str:
    if n < 1024:
        return f"{n} B"
    elif n < 1024**2:
        return f"{n/1024:.1f} KB"
    elif n < 1024**3:
        return f"{n/1024**2:.1f} MB"
    return f"{n/1024**3:.1f} GB"
