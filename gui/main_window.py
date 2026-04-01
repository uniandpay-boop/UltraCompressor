"""
UltraCompressor v3.0 - 메인 GUI 윈도우
PyQt6 완전 다크모드 UI (UI 버그 수정 + 가이드 탭 포함)
"""

import os
import sys
import time
from pathlib import Path
from typing import Optional, List

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QLabel, QPushButton, QComboBox,
    QCheckBox, QLineEdit, QProgressBar,
    QFileDialog, QMessageBox, QFrame, QSplitter,
    QTextEdit, QGroupBox, QScrollArea, QSizePolicy,
    QApplication, QSpacerItem, QGridLayout, QSpinBox,
    QStatusBar, QToolBar, QListWidget, QListWidgetItem,
    QAbstractItemView, QTreeWidget, QTreeWidgetItem,
    QMenu, QInputDialog, QSlider, QButtonGroup, QRadioButton,
    QToolButton,
)
from PyQt6.QtCore import (
    Qt, QThread, pyqtSignal, pyqtSlot, QTimer, QSize,
    QPropertyAnimation, QEasingCurve,
)
from PyQt6.QtGui import (
    QFont, QColor, QPalette, QIcon, QPixmap, QPainter,
    QLinearGradient, QBrush, QAction, QKeySequence,
    QDragEnterEvent, QDropEvent, QCursor, QFontMetrics,
)

from gui.drop_zone       import DropZoneWidget
from gui.speed_graph     import SpeedGraphWidget
from gui.password_widget import PasswordWidget
from utils.thread_pool   import (
    CompressionWorker, DecompressionWorker, AnalysisWorker, WipeWorker
)

# ─── 색상 팔레트 ─────────────────────────────────────────────
C = {
    'bg'           : '#0d1117',
    'bg_alt'       : '#161b22',
    'bg_card'      : '#1c2128',
    'border'       : '#30363d',
    'accent'       : '#58a6ff',
    'accent_hover' : '#79b8ff',
    'success'      : '#3fb950',
    'warning'      : '#d29922',
    'error'        : '#f85149',
    'text'         : '#e6edf3',
    'text_dim'     : '#8b949e',
    'text_muted'   : '#484f58',
    'progress'     : '#238636',
    'red_btn'      : '#da3633',
    'red_hover'    : '#f85149',
    'green_btn'    : '#238636',
    'green_hover'  : '#2ea043',
    'blue_btn'     : '#1f6feb',
    'blue_hover'   : '#388bfd',
    'guide_bg'     : '#161b22',
    'guide_section': '#1c2128',
}

GLOBAL_STYLE = f"""
QMainWindow, QWidget {{
    background-color: {C['bg']};
    color: {C['text']};
    font-family: 'Segoe UI', 'Malgun Gothic', 'Apple SD Gothic Neo', sans-serif;
    font-size: 13px;
}}
QTabWidget::pane {{
    border: 1px solid {C['border']};
    border-radius: 8px;
    background-color: {C['bg_alt']};
}}
QTabBar::tab {{
    background-color: {C['bg']};
    color: {C['text_dim']};
    padding: 10px 16px;
    border: none;
    border-bottom: 2px solid transparent;
    font-size: 12px;
    min-width: 70px;
}}
QTabBar::tab:selected {{
    color: {C['accent']};
    border-bottom: 2px solid {C['accent']};
    background-color: {C['bg_alt']};
}}
QTabBar::tab:hover {{ color: {C['text']}; }}

QPushButton {{
    background-color: {C['green_btn']};
    color: {C['text']};
    border: none;
    border-radius: 6px;
    padding: 8px 16px;
    font-size: 12px;
    font-weight: 600;
    min-height: 28px;
}}
QPushButton:hover {{ background-color: {C['green_hover']}; }}
QPushButton:disabled {{
    background-color: {C['bg_card']};
    color: {C['text_muted']};
}}
QPushButton#btn_blue {{
    background-color: {C['blue_btn']};
}}
QPushButton#btn_blue:hover {{ background-color: {C['blue_hover']}; }}
QPushButton#btn_red {{
    background-color: {C['red_btn']};
}}
QPushButton#btn_red:hover {{ background-color: {C['red_hover']}; }}
QPushButton#btn_gray {{
    background-color: {C['bg_card']};
    border: 1px solid {C['border']};
    color: {C['text_dim']};
}}
QPushButton#btn_gray:hover {{
    background-color: {C['border']};
    color: {C['text']};
}}

QComboBox {{
    background-color: {C['bg_card']};
    border: 1px solid {C['border']};
    border-radius: 6px;
    padding: 6px 10px;
    color: {C['text']};
    min-height: 28px;
}}
QComboBox::drop-down {{ border: none; width: 20px; }}
QComboBox QAbstractItemView {{
    background-color: {C['bg_alt']};
    color: {C['text']};
    border: 1px solid {C['border']};
    selection-background-color: {C['accent']};
}}

QSpinBox, QLineEdit {{
    background-color: {C['bg_card']};
    border: 1px solid {C['border']};
    border-radius: 6px;
    padding: 6px 10px;
    color: {C['text']};
    min-height: 28px;
}}
QSpinBox:focus, QLineEdit:focus {{ border-color: {C['accent']}; }}

QProgressBar {{
    background-color: {C['bg_card']};
    border: none;
    border-radius: 4px;
    text-align: center;
    color: {C['text']};
    font-size: 11px;
}}
QProgressBar::chunk {{
    background-color: {C['progress']};
    border-radius: 4px;
}}

QGroupBox {{
    border: 1px solid {C['border']};
    border-radius: 8px;
    margin-top: 14px;
    padding: 10px 8px 8px 8px;
    color: {C['text_dim']};
    font-size: 12px;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 6px;
    color: {C['accent']};
    font-size: 12px;
    font-weight: bold;
}}

QCheckBox {{ color: {C['text_dim']}; spacing: 6px; min-height: 24px; }}
QCheckBox::indicator {{
    width: 16px; height: 16px;
    border: 1px solid {C['border']};
    border-radius: 3px;
    background-color: {C['bg_card']};
}}
QCheckBox::indicator:checked {{
    background-color: {C['accent']};
    border-color: {C['accent']};
}}

QTextEdit, QListWidget, QTreeWidget {{
    background-color: {C['bg_alt']};
    border: 1px solid {C['border']};
    border-radius: 6px;
    color: {C['text']};
    font-size: 12px;
}}
QScrollBar:vertical {{
    background: {C['bg']};
    width: 8px;
    border-radius: 4px;
}}
QScrollBar::handle:vertical {{
    background: {C['border']};
    border-radius: 4px;
    min-height: 20px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
QScrollBar:horizontal {{
    background: {C['bg']};
    height: 8px;
    border-radius: 4px;
}}
QScrollBar::handle:horizontal {{
    background: {C['border']};
    border-radius: 4px;
    min-width: 20px;
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0px; }}
QStatusBar {{
    background-color: {C['bg_alt']};
    color: {C['text_dim']};
    border-top: 1px solid {C['border']};
    padding: 2px 8px;
    font-size: 11px;
}}
QLabel {{ color: {C['text_dim']}; }}
QLabel#title_label {{
    color: {C['text']};
    font-size: 20px;
    font-weight: bold;
}}
QLabel#section_label {{
    color: {C['accent']};
    font-size: 12px;
    font-weight: bold;
}}
QToolButton {{
    background: transparent;
    border: none;
    color: {C['text_dim']};
    font-size: 12px;
    padding: 4px 8px;
    text-align: left;
}}
QToolButton:hover {{
    color: {C['accent']};
    background: {C['bg_card']};
    border-radius: 4px;
}}
"""


# ─── 헬퍼 위젯 ───────────────────────────────────────────────
def _sep():
    line = QFrame()
    line.setFrameShape(QFrame.Shape.HLine)
    line.setStyleSheet(
        f"color: {C['border']}; background-color: {C['border']};"
    )
    line.setFixedHeight(1)
    return line


def _label(text, color=None, size=12, bold=False, wrap=False):
    lbl = QLabel(text)
    style = f"font-size: {size}px;"
    if color:
        style += f" color: {color};"
    if bold:
        style += " font-weight: bold;"
    lbl.setStyleSheet(style)
    if wrap:
        lbl.setWordWrap(True)
    return lbl


def _elided_label(text: str, width: int = 200) -> QLabel:
    """긴 텍스트를 말줄임(...) 처리하는 라벨"""
    lbl = QLabel()
    lbl.setMaximumWidth(width)
    lbl.setSizePolicy(
        QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
    )
    lbl.setTextFormat(Qt.TextFormat.PlainText)
    fm    = QFontMetrics(lbl.font())
    elided = fm.elidedText(text, Qt.TextElideMode.ElideRight, width)
    lbl.setText(elided)
    lbl.setToolTip(text)
    return lbl


# ─── 접기/펼치기 섹션 위젯 ───────────────────────────────────
class CollapsibleSection(QWidget):
    """가이드 탭용 접기/펼치기 섹션"""

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self._expanded = True
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # 헤더 버튼
        self._toggle = QToolButton()
        self._toggle.setText(f"▼  {title}")
        self._toggle.setStyleSheet(f"""
            QToolButton {{
                background-color: {C['bg_card']};
                border: 1px solid {C['border']};
                border-radius: 6px;
                color: {C['accent']};
                font-size: 13px;
                font-weight: bold;
                padding: 8px 12px;
                text-align: left;
                min-height: 32px;
            }}
            QToolButton:hover {{
                background-color: {C['border']};
                color: {C['accent_hover']};
            }}
        """)
        self._toggle.setCheckable(True)
        self._toggle.setChecked(True)
        self._toggle.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self._toggle.clicked.connect(self._on_toggle)
        layout.addWidget(self._toggle)

        # 콘텐츠 컨테이너
        self._content = QWidget()
        self._content.setStyleSheet(f"""
            QWidget {{
                background-color: {C['guide_section']};
                border: 1px solid {C['border']};
                border-top: none;
                border-radius: 0 0 6px 6px;
            }}
        """)
        layout.addWidget(self._content)

    def _on_toggle(self, checked: bool):
        self._expanded = checked
        self._content.setVisible(checked)
        title_text = self._toggle.text()[3:]  # "▼  " 또는 "▶  " 제거
        self._toggle.setText(
            f"{'▼' if checked else '▶'}  {title_text}"
        )

    def set_content_layout(self, layout):
        self._content.setLayout(layout)


# ─── 메인 윈도우 ─────────────────────────────────────────────
class UltraCompressorWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("⚡ UltraCompressor v3.0")
        self.setMinimumSize(860, 640)
        self.resize(1080, 760)
        self.setStyleSheet(GLOBAL_STYLE)

        # DPI 스케일링 정책
        try:
            from PyQt6.QtCore import Qt as Qt_
            QApplication.instance().setHighDpiScaleFactorRoundingPolicy(
                Qt_.HighDpiScaleFactorRoundingPolicy.PassThrough
            )
        except Exception:
            pass

        self._input_paths: List[str] = []
        self._current_worker: Optional[QThread] = None
        self._compress_start_time: float = 0.0

        self._build_ui()
        self._build_statusbar()
        self._connect_signals()
        self._setup_shortcuts()
        self._update_ui_state()

    # ────────────────────────────────────────────────────────
    # UI 구성
    # ────────────────────────────────────────────────────────
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(14, 10, 14, 10)
        root.setSpacing(10)

        root.addWidget(self._build_header())
        root.addWidget(_sep())

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(False)
        self.tabs.addTab(self._build_compress_tab(),  "🗜 압축")
        self.tabs.addTab(self._build_extract_tab(),   "📂 해제")
        self.tabs.addTab(self._build_tools_tab(),     "🔧 도구")
        self.tabs.addTab(self._build_settings_tab(),  "⚙️ 설정")
        self.tabs.addTab(self._build_guide_tab(),     "📖 가이드")
        self.tabs.addTab(self._build_about_tab(),     "ℹ️ 정보")
        root.addWidget(self.tabs, stretch=1)

        root.addWidget(_sep())
        root.addWidget(self._build_progress_area())

    def _build_header(self) -> QWidget:
        w = QWidget()
        w.setFixedHeight(48)
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(8)

        logo = QLabel("⚡")
        logo.setStyleSheet("font-size: 28px;")
        logo.setFixedWidth(36)
        h.addWidget(logo)

        title = QLabel("UltraCompressor")
        title.setObjectName("title_label")
        title.setFixedHeight(36)
        h.addWidget(title)

        ver = QLabel("v3.0")
        ver.setStyleSheet(
            f"color: {C['accent']}; font-size: 12px; font-weight: bold; margin-left: 4px;"
        )
        ver.setAlignment(Qt.AlignmentFlag.AlignBottom)
        ver.setFixedHeight(36)
        h.addWidget(ver)
        h.addStretch()

        self._status_pill = QLabel("대기 중")
        self._status_pill.setFixedHeight(28)
        self._status_pill.setMinimumWidth(80)
        self._status_pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._status_pill.setStyleSheet(f"""
            background-color: {C['bg_card']};
            border: 1px solid {C['border']};
            border-radius: 12px;
            padding: 2px 12px;
            color: {C['text_dim']};
            font-size: 11px;
        """)
        h.addWidget(self._status_pill)
        return w

    # ── 압축 탭 ─────────────────────────────────────────────
    def _build_compress_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # 드래그앤드롭
        self.drop_zone = DropZoneWidget()
        self.drop_zone.setFixedHeight(100)
        layout.addWidget(self.drop_zone)

        # 파일 목록
        list_grp = QGroupBox("선택된 파일/폴더")
        list_layout = QVBoxLayout(list_grp)
        list_layout.setContentsMargins(8, 8, 8, 8)
        list_layout.setSpacing(6)

        self.file_list = QListWidget()
        self.file_list.setFixedHeight(90)
        self.file_list.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection
        )
        self.file_list.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )
        self.file_list.customContextMenuRequested.connect(self._file_list_menu)
        list_layout.addWidget(self.file_list)

        fl_row = QHBoxLayout()
        fl_row.setSpacing(6)
        self.add_file_btn = QPushButton("+ 파일")
        self.add_file_btn.setObjectName("btn_gray")
        self.add_file_btn.setFixedHeight(30)
        self.add_dir_btn  = QPushButton("+ 폴더")
        self.add_dir_btn.setObjectName("btn_gray")
        self.add_dir_btn.setFixedHeight(30)
        self.clear_btn    = QPushButton("전체 삭제")
        self.clear_btn.setObjectName("btn_gray")
        self.clear_btn.setFixedHeight(30)
        fl_row.addWidget(self.add_file_btn)
        fl_row.addWidget(self.add_dir_btn)
        fl_row.addStretch()
        fl_row.addWidget(self.clear_btn)
        list_layout.addLayout(fl_row)
        layout.addWidget(list_grp)

        # 설정 2열 ─ QSplitter 사용 (겹침 방지)
        settings_splitter = QSplitter(Qt.Orientation.Horizontal)
        settings_splitter.setHandleWidth(6)
        settings_splitter.setStyleSheet(
            "QSplitter::handle { background: #30363d; border-radius: 3px; }"
        )

        # 왼쪽: 압축 설정
        left_grp = QGroupBox("압축 설정")
        left_layout = QGridLayout(left_grp)
        left_layout.setColumnStretch(1, 1)
        left_layout.setVerticalSpacing(8)
        left_layout.setHorizontalSpacing(10)

        left_layout.addWidget(_label("알고리즘", size=12), 0, 0)
        self.algo_combo = QComboBox()
        self.algo_combo.addItems([
            "🤖 AI 자동 추천",
            "⚡ Zstd Lv22 (최강)",
            "🔥 Zstd Lv19 (균형)",
            "🏋 LZMA2 Ultra",
            "📦 Gzip (범용)",
            "🗜 BZ2",
            "📁 Store (무압축)",
        ])
        self.algo_combo.setMinimumWidth(160)
        left_layout.addWidget(self.algo_combo, 0, 1)

        left_layout.addWidget(_label("출력 파일", size=12), 1, 0)
        out_row = QHBoxLayout()
        out_row.setSpacing(4)
        self.output_edit = QLineEdit()
        self.output_edit.setPlaceholderText("자동 설정")
        out_row.addWidget(self.output_edit)
        self.browse_out_btn = QPushButton("…")
        self.browse_out_btn.setFixedSize(30, 30)
        self.browse_out_btn.setObjectName("btn_gray")
        out_row.addWidget(self.browse_out_btn)
        out_w = QWidget()
        out_w.setLayout(out_row)
        left_layout.addWidget(out_w, 1, 1)

        left_layout.addWidget(_label("분할 크기", size=12), 2, 0)
        self.split_spin = QSpinBox()
        self.split_spin.setRange(0, 99999)
        self.split_spin.setValue(0)
        self.split_spin.setSuffix(" MB  (0=미분할)")
        left_layout.addWidget(self.split_spin, 2, 1)

        settings_splitter.addWidget(left_grp)

        # 오른쪽: 암호화/옵션
        right_grp = QGroupBox("암호화 / 옵션")
        right_layout = QVBoxLayout(right_grp)
        right_layout.setContentsMargins(8, 12, 8, 8)
        right_layout.setSpacing(8)

        self.pw_widget = PasswordWidget(label="AES-256 비밀번호 (선택)")
        right_layout.addWidget(self.pw_widget)

        opts_row = QHBoxLayout()
        opts_row.setSpacing(10)
        self.solid_check    = QCheckBox("솔리드")
        self.wipe_src_check = QCheckBox("원본 삭제")
        self.checksum_check = QCheckBox("체크섬")
        self.checksum_check.setChecked(True)
        opts_row.addWidget(self.solid_check)
        opts_row.addWidget(self.wipe_src_check)
        opts_row.addWidget(self.checksum_check)
        opts_row.addStretch()
        right_layout.addLayout(opts_row)

        settings_splitter.addWidget(right_grp)
        settings_splitter.setSizes([420, 380])
        layout.addWidget(settings_splitter)

        # AI 추천 라벨
        self.ai_label = QLabel("🤖 AI 분석: 파일을 추가하면 최적 설정을 자동 추천합니다")
        self.ai_label.setWordWrap(True)
        self.ai_label.setMinimumHeight(32)
        self.ai_label.setStyleSheet(
            f"background-color: {C['bg_card']}; border: 1px solid {C['border']}; "
            f"border-radius: 6px; padding: 6px 10px; color: {C['text_dim']}; font-size: 12px;"
        )
        layout.addWidget(self.ai_label)

        # 압축 시작 버튼
        self.compress_btn = QPushButton("🚀  압축 시작  (Ctrl+Enter)")
        self.compress_btn.setFixedHeight(42)
        self.compress_btn.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 {C['green_btn']}, stop:1 {C['blue_btn']});
                color: #fff;
                font-size: 14px;
                font-weight: bold;
                border-radius: 8px;
                border: none;
            }}
            QPushButton:hover {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 {C['green_hover']}, stop:1 {C['blue_hover']});
            }}
            QPushButton:disabled {{
                background: {C['bg_card']};
                color: {C['text_muted']};
            }}
        """)
        layout.addWidget(self.compress_btn)
        return w

    # ── 압축 해제 탭 ─────────────────────────────────────────
    def _build_extract_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        self.extract_drop = DropZoneWidget()
        self.extract_drop.setFixedHeight(90)
        self.extract_drop.main_label.setText("압축 파일을 드래그하거나 클릭하여 선택")
        layout.addWidget(self.extract_drop)

        # 압축 파일 경로
        path_grp = QGroupBox("압축 파일")
        path_layout = QHBoxLayout(path_grp)
        path_layout.setSpacing(6)
        self.extract_path_edit = QLineEdit()
        self.extract_path_edit.setPlaceholderText("압축 파일 경로...")
        self.extract_browse_btn = QPushButton("…")
        self.extract_browse_btn.setFixedSize(30, 30)
        self.extract_browse_btn.setObjectName("btn_gray")
        path_layout.addWidget(self.extract_path_edit)
        path_layout.addWidget(self.extract_browse_btn)
        layout.addWidget(path_grp)

        # 출력 폴더
        out_grp = QGroupBox("출력 폴더")
        out_layout = QHBoxLayout(out_grp)
        out_layout.setSpacing(6)
        self.extract_out_edit = QLineEdit()
        self.extract_out_edit.setPlaceholderText("자동 (압축 파일 위치)")
        self.extract_out_browse = QPushButton("…")
        self.extract_out_browse.setFixedSize(30, 30)
        self.extract_out_browse.setObjectName("btn_gray")
        out_layout.addWidget(self.extract_out_edit)
        out_layout.addWidget(self.extract_out_browse)
        layout.addWidget(out_grp)

        # 비밀번호 + 옵션 ─ 스플리터로 겹침 방지
        ext_splitter = QSplitter(Qt.Orientation.Horizontal)
        ext_splitter.setHandleWidth(6)
        ext_splitter.setStyleSheet(
            "QSplitter::handle { background: #30363d; border-radius: 3px; }"
        )

        pw_grp = QGroupBox("비밀번호 (암호화 파일)")
        pw_layout = QVBoxLayout(pw_grp)
        pw_layout.setContentsMargins(8, 12, 8, 8)
        self.extract_pw_widget = PasswordWidget(label="비밀번호")
        pw_layout.addWidget(self.extract_pw_widget)
        ext_splitter.addWidget(pw_grp)

        ext_grp = QGroupBox("옵션")
        ext_layout = QVBoxLayout(ext_grp)
        ext_layout.setSpacing(8)
        self.preview_btn = QPushButton("🔍 내용 미리보기")
        self.preview_btn.setObjectName("btn_gray")
        self.preview_btn.setFixedHeight(32)
        ext_layout.addWidget(self.preview_btn)
        self.verify_ext_check = QCheckBox("추출 후 체크섬 검증")
        self.verify_ext_check.setChecked(True)
        ext_layout.addWidget(self.verify_ext_check)
        ext_layout.addStretch()
        ext_splitter.addWidget(ext_grp)

        ext_splitter.setSizes([500, 280])
        layout.addWidget(ext_splitter)

        # 해제 버튼
        self.extract_btn = QPushButton("📂  압축 해제")
        self.extract_btn.setFixedHeight(42)
        self.extract_btn.setStyleSheet(f"""
            QPushButton {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 {C['blue_btn']}, stop:1 #1f3a6e);
                color: #fff; font-size: 14px; font-weight: bold;
                border-radius: 8px; border: none;
            }}
            QPushButton:hover {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 {C['blue_hover']}, stop:1 #2d5bb5);
            }}
            QPushButton:disabled {{
                background: {C['bg_card']}; color: {C['text_muted']};
            }}
        """)
        layout.addWidget(self.extract_btn)
        layout.addStretch()
        return w

    # ── 도구 탭 ──────────────────────────────────────────────
    def _build_tools_tab(self) -> QWidget:
        w = QWidget()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        inner = QWidget()
        layout = QVBoxLayout(inner)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # 체크섬
        cs_grp = QGroupBox("체크섬 계산 / 검증")
        cs_layout = QVBoxLayout(cs_grp)
        cs_layout.setSpacing(6)
        cs_path_row = QHBoxLayout()
        cs_path_row.setSpacing(6)
        self.cs_path_edit = QLineEdit()
        self.cs_path_edit.setPlaceholderText("파일 경로...")
        self.cs_browse_btn = QPushButton("📂")
        self.cs_browse_btn.setFixedSize(32, 32)
        self.cs_browse_btn.setObjectName("btn_gray")
        cs_path_row.addWidget(self.cs_path_edit)
        cs_path_row.addWidget(self.cs_browse_btn)
        cs_layout.addLayout(cs_path_row)

        cs_opt_row = QHBoxLayout()
        cs_opt_row.setSpacing(12)
        self.cs_crc32  = QCheckBox("CRC32");  self.cs_crc32.setChecked(True)
        self.cs_md5    = QCheckBox("MD5");    self.cs_md5.setChecked(True)
        self.cs_sha256 = QCheckBox("SHA256"); self.cs_sha256.setChecked(True)
        self.cs_sha512 = QCheckBox("SHA512")
        self.cs_calc_btn = QPushButton("계산")
        self.cs_calc_btn.setObjectName("btn_blue")
        self.cs_calc_btn.setFixedHeight(32)
        cs_opt_row.addWidget(self.cs_crc32)
        cs_opt_row.addWidget(self.cs_md5)
        cs_opt_row.addWidget(self.cs_sha256)
        cs_opt_row.addWidget(self.cs_sha512)
        cs_opt_row.addStretch()
        cs_opt_row.addWidget(self.cs_calc_btn)
        cs_layout.addLayout(cs_opt_row)

        self.cs_result = QTextEdit()
        self.cs_result.setReadOnly(True)
        self.cs_result.setFixedHeight(72)
        self.cs_result.setPlaceholderText("체크섬 결과...")
        cs_layout.addWidget(self.cs_result)
        layout.addWidget(cs_grp)

        # 안전 삭제
        wipe_grp = QGroupBox("DoD 7패스 안전 삭제")
        wipe_layout = QVBoxLayout(wipe_grp)
        wipe_layout.setSpacing(6)
        wipe_path_row = QHBoxLayout()
        wipe_path_row.setSpacing(6)
        self.wipe_path_edit = QLineEdit()
        self.wipe_path_edit.setPlaceholderText("삭제할 파일 경로...")
        self.wipe_browse_btn = QPushButton("📂")
        self.wipe_browse_btn.setFixedSize(32, 32)
        self.wipe_browse_btn.setObjectName("btn_gray")
        self.wipe_btn = QPushButton("🔥 안전 삭제")
        self.wipe_btn.setObjectName("btn_red")
        self.wipe_btn.setFixedHeight(32)
        wipe_path_row.addWidget(self.wipe_path_edit)
        wipe_path_row.addWidget(self.wipe_browse_btn)
        wipe_path_row.addWidget(self.wipe_btn)
        wipe_layout.addLayout(wipe_path_row)
        warn_lbl = QLabel("⚠ DoD 5220.22-M 7패스 덮어쓰기 — 복구 불가능")
        warn_lbl.setStyleSheet(
            f"color: {C['warning']}; font-size: 11px; padding: 2px 0;"
        )
        wipe_layout.addWidget(warn_lbl)
        layout.addWidget(wipe_grp)

        # 우클릭 메뉴 등록
        menu_grp = QGroupBox("Windows 탐색기 우클릭 메뉴")
        menu_layout = QVBoxLayout(menu_grp)
        menu_layout.setSpacing(8)

        menu_info = QLabel(
            "파일/폴더를 우클릭할 때 UltraCompressor 메뉴를 표시합니다.\n"
            "등록/제거 시 관리자 권한이 자동 요청됩니다."
        )
        menu_info.setWordWrap(True)
        menu_info.setStyleSheet(
            f"color: {C['text_dim']}; font-size: 11px; "
            f"background: {C['bg_card']}; border-radius: 4px; padding: 6px 8px;"
        )
        menu_layout.addWidget(menu_info)

        menu_btn_row = QHBoxLayout()
        menu_btn_row.setSpacing(8)
        self.reg_menu_btn   = QPushButton("✅  메뉴 등록")
        self.reg_menu_btn.setObjectName("btn_blue")
        self.reg_menu_btn.setFixedHeight(36)
        self.unreg_menu_btn = QPushButton("❌  메뉴 제거")
        self.unreg_menu_btn.setObjectName("btn_gray")
        self.unreg_menu_btn.setFixedHeight(36)
        self.open_reg_btn   = QPushButton("📁  .reg 파일 열기")
        self.open_reg_btn.setObjectName("btn_gray")
        self.open_reg_btn.setFixedHeight(36)
        menu_btn_row.addWidget(self.reg_menu_btn)
        menu_btn_row.addWidget(self.unreg_menu_btn)
        menu_btn_row.addWidget(self.open_reg_btn)
        menu_btn_row.addStretch()
        menu_layout.addLayout(menu_btn_row)

        self.reg_status_lbl = QLabel("")
        self.reg_status_lbl.setWordWrap(True)
        self.reg_status_lbl.setStyleSheet(f"color: {C['text_dim']}; font-size: 11px;")
        menu_layout.addWidget(self.reg_status_lbl)
        layout.addWidget(menu_grp)

        layout.addStretch()
        scroll.setWidget(inner)

        outer = QVBoxLayout(w)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        return w

    # ── 설정 탭 ──────────────────────────────────────────────
    def _build_settings_tab(self) -> QWidget:
        w = QWidget()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        inner = QWidget()
        layout = QVBoxLayout(inner)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # 성능 설정
        perf_grp = QGroupBox("성능 설정")
        perf_layout = QGridLayout(perf_grp)
        perf_layout.setColumnStretch(1, 1)
        perf_layout.setVerticalSpacing(8)
        perf_layout.setHorizontalSpacing(12)

        import multiprocessing
        cpu = multiprocessing.cpu_count()

        perf_layout.addWidget(_label("스레드 수", size=12), 0, 0)
        self.threads_spin = QSpinBox()
        self.threads_spin.setRange(1, cpu * 2)
        self.threads_spin.setValue(min(cpu, 16))
        self.threads_spin.setSuffix(f"  (최대 {cpu * 2})")
        perf_layout.addWidget(self.threads_spin, 0, 1)

        perf_layout.addWidget(_label("mmap 임계값", size=12), 1, 0)
        self.mmap_spin = QSpinBox()
        self.mmap_spin.setRange(1, 1024)
        self.mmap_spin.setValue(32)
        self.mmap_spin.setSuffix(" MB 이상 mmap")
        perf_layout.addWidget(self.mmap_spin, 1, 1)

        perf_layout.addWidget(_label("청크 크기", size=12), 2, 0)
        self.chunk_combo = QComboBox()
        self.chunk_combo.addItems(["4 MB (기본)", "8 MB", "16 MB", "32 MB (대용량)"])
        perf_layout.addWidget(self.chunk_combo, 2, 1)
        layout.addWidget(perf_grp)

        # 보안 설정
        sec_grp = QGroupBox("보안 설정")
        sec_layout = QGridLayout(sec_grp)
        sec_layout.setColumnStretch(1, 1)
        sec_layout.setVerticalSpacing(8)
        sec_layout.setHorizontalSpacing(12)

        sec_layout.addWidget(_label("KDF 알고리즘", size=12), 0, 0)
        self.kdf_combo = QComboBox()
        try:
            from argon2.low_level import Type
            self.kdf_combo.addItem("Argon2id (권장, 최강)")
        except ImportError:
            pass
        self.kdf_combo.addItem("PBKDF2-SHA256 (600k 라운드)")
        sec_layout.addWidget(self.kdf_combo, 0, 1)

        sec_layout.addWidget(_label("기본 알고리즘", size=12), 1, 0)
        self.default_algo = QComboBox()
        self.default_algo.addItems(["AI 자동", "Zstd 22", "LZMA2", "Gzip"])
        sec_layout.addWidget(self.default_algo, 1, 1)
        layout.addWidget(sec_grp)

        # 암호화 구성 정보
        try:
            from core.crypto import get_crypto_info
            info = get_crypto_info()
            info_grp = QGroupBox("현재 암호화 구성")
            info_layout = QGridLayout(info_grp)
            info_layout.setColumnStretch(1, 1)
            info_layout.setVerticalSpacing(6)
            for i, (k, v) in enumerate(info.items()):
                info_layout.addWidget(_label(str(k), C['text_dim'], 11), i, 0)
                val_lbl = _label(str(v), C['text'], 11)
                val_lbl.setWordWrap(True)
                info_layout.addWidget(val_lbl, i, 1)
            layout.addWidget(info_grp)
        except Exception:
            pass

        layout.addStretch()
        scroll.setWidget(inner)

        outer = QVBoxLayout(w)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        return w

    # ── 가이드 탭 (신규) ─────────────────────────────────────
    def _build_guide_tab(self) -> QWidget:
        w = QWidget()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(f"QScrollArea {{ background: {C['bg']}; border: none; }}")

        inner = QWidget()
        inner.setStyleSheet(f"background: {C['bg']};")
        layout = QVBoxLayout(inner)
        layout.setContentsMargins(12, 12, 12, 20)
        layout.setSpacing(10)

        # 타이틀
        title = _label("📖  UltraCompressor 사용 가이드",
                        C['text'], 16, bold=True)
        title.setContentsMargins(0, 0, 0, 4)
        layout.addWidget(title)
        layout.addWidget(_sep())

        # ── 섹션 1: 빠른 시작 ─────────────────────────────────
        sec1 = CollapsibleSection("⚡  빠른 시작 (30초 완성)")
        c1   = QVBoxLayout()
        c1.setContentsMargins(14, 10, 14, 12)
        c1.setSpacing(8)
        steps = [
            ("1", "파일/폴더를 드래그앤드롭 영역에 끌어다 놓거나\n   '+ 파일' / '+ 폴더' 버튼으로 추가합니다."),
            ("2", "알고리즘을 선택합니다.\n   처음이라면 '🤖 AI 자동 추천' 을 권장합니다."),
            ("3", "비밀번호가 필요하다면 입력합니다 (선택)."),
            ("4", "'🚀 압축 시작' 버튼을 클릭합니다.\n   단축키: Ctrl + Enter"),
            ("5", "진행 바와 속도 그래프로 실시간 진행 상황을 확인합니다."),
        ]
        for num, desc in steps:
            row = QHBoxLayout()
            num_lbl = QLabel(num)
            num_lbl.setFixedSize(26, 26)
            num_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            num_lbl.setStyleSheet(f"""
                background: {C['accent']}; color: #fff;
                border-radius: 13px; font-weight: bold; font-size: 12px;
            """)
            row.addWidget(num_lbl)
            desc_lbl = QLabel(desc)
            desc_lbl.setWordWrap(True)
            desc_lbl.setStyleSheet(f"color: {C['text']}; font-size: 12px;")
            desc_lbl.setContentsMargins(8, 0, 0, 0)
            row.addWidget(desc_lbl, stretch=1)
            c1.addLayout(row)
        sec1.set_content_layout(c1)
        layout.addWidget(sec1)

        # ── 섹션 2: 알고리즘 선택 가이드 ─────────────────────
        sec2 = CollapsibleSection("🗜  알고리즘 선택 가이드")
        c2   = QGridLayout()
        c2.setContentsMargins(14, 10, 14, 12)
        c2.setColumnStretch(1, 1)
        c2.setVerticalSpacing(8)
        c2.setHorizontalSpacing(12)

        algo_guide = [
            ("⚡ Zstd Lv22",  C['success'],
             "최고 압축률 + 빠른 속도  ← 일반 파일 권장",
             "속도: ★★★★☆  압축: ★★★★★"),
            ("🔥 Zstd Lv19",  C['accent'],
             "균형 모드 — 대용량 파일에 최적",
             "속도: ★★★★★  압축: ★★★★☆"),
            ("🏋 LZMA2 Ultra", C['warning'],
             "최소 파일 크기 — 속도 느림, 배포용",
             "속도: ★★☆☆☆  압축: ★★★★★"),
            ("📦 Gzip",        C['text_dim'],
             "Linux/Mac 범용 호환 (.tar.gz)",
             "속도: ★★★★☆  압축: ★★★☆☆"),
            ("🗜 BZ2",         C['text_dim'],
             "중간 압축률, 레거시 호환",
             "속도: ★★★☆☆  압축: ★★★★☆"),
            ("📁 Store",       C['text_muted'],
             "압축 없이 묶기만 — 이미 압축된 파일용",
             "속도: ★★★★★  압축: ☆☆☆☆☆"),
        ]
        for i, (name, color, desc, stars) in enumerate(algo_guide):
            name_lbl = QLabel(name)
            name_lbl.setStyleSheet(
                f"color: {color}; font-weight: bold; font-size: 12px; min-width: 120px;"
            )
            c2.addWidget(name_lbl, i, 0)
            info_lbl = QLabel(f"{desc}\n{stars}")
            info_lbl.setWordWrap(True)
            info_lbl.setStyleSheet(f"color: {C['text']}; font-size: 11px;")
            c2.addWidget(info_lbl, i, 1)
        sec2.set_content_layout(c2)
        layout.addWidget(sec2)

        # ── 섹션 3: 압축 해제 ─────────────────────────────────
        sec3 = CollapsibleSection("📂  압축 해제 방법")
        c3   = QVBoxLayout()
        c3.setContentsMargins(14, 10, 14, 12)
        c3.setSpacing(6)
        extract_items = [
            ("드래그앤드롭",  "압축 파일을 '📂 해제' 탭의 드롭 영역에 끌어다 놓기"),
            ("우클릭 메뉴",   "탐색기에서 파일 우클릭 → UltraCompressor → 여기에 풀기"),
            ("파일 선택",     "'📂 해제' 탭 → '…' 버튼으로 파일 선택 → '📂 압축 해제' 클릭"),
            ("미리보기",      "해제 전 '🔍 내용 미리보기'로 파일 목록 확인 + 선택적 추출 가능"),
            ("암호화 파일",   "비밀번호 입력란에 암호 입력 후 해제"),
        ]
        for method, desc in extract_items:
            row = QHBoxLayout()
            m_lbl = QLabel(f"• {method}")
            m_lbl.setFixedWidth(100)
            m_lbl.setStyleSheet(
                f"color: {C['accent']}; font-weight: bold; font-size: 12px;"
            )
            d_lbl = QLabel(desc)
            d_lbl.setWordWrap(True)
            d_lbl.setStyleSheet(f"color: {C['text']}; font-size: 12px;")
            row.addWidget(m_lbl)
            row.addWidget(d_lbl, stretch=1)
            c3.addLayout(row)
        sec3.set_content_layout(c3)
        layout.addWidget(sec3)

        # ── 섹션 4: 우클릭 메뉴 등록 ─────────────────────────
        sec4 = CollapsibleSection("🖱  우클릭 메뉴 등록 방법")
        c4   = QVBoxLayout()
        c4.setContentsMargins(14, 10, 14, 12)
        c4.setSpacing(8)

        reg_intro = QLabel(
            "Windows 탐색기에서 파일/폴더를 우클릭할 때\n"
            "UltraCompressor 메뉴를 바로 사용할 수 있습니다."
        )
        reg_intro.setWordWrap(True)
        reg_intro.setStyleSheet(f"color: {C['text']}; font-size: 12px;")
        c4.addWidget(reg_intro)

        reg_methods = [
            ("방법 1 (자동)", f"'🔧 도구' 탭 → '✅ 메뉴 등록' 클릭\n"
                              f"→ UAC 권한 요청 팝업에서 '예' 선택\n"
                              f"→ 즉시 등록 완료!"),
            ("방법 2 (수동)", f"install.bat 실행 시 마지막 단계에서 자동 등록\n"
                              f"또는 register_menu.bat 을 관리자 권한으로 실행"),
            ("방법 3 (.reg)", f"'🔧 도구' 탭 → '📁 .reg 파일 열기' 클릭\n"
                              f"→ register_menu.reg 를 더블클릭하여 가져오기"),
        ]
        for method, desc in reg_methods:
            box = QFrame()
            box.setStyleSheet(f"""
                QFrame {{
                    background: {C['bg_card']};
                    border: 1px solid {C['border']};
                    border-radius: 6px;
                    padding: 4px;
                }}
            """)
            box_layout = QVBoxLayout(box)
            box_layout.setContentsMargins(10, 6, 10, 8)
            box_layout.setSpacing(4)
            title_lbl = QLabel(method)
            title_lbl.setStyleSheet(
                f"color: {C['accent']}; font-weight: bold; font-size: 12px; border: none;"
            )
            box_layout.addWidget(title_lbl)
            desc_lbl = QLabel(desc)
            desc_lbl.setWordWrap(True)
            desc_lbl.setStyleSheet(
                f"color: {C['text']}; font-size: 12px; border: none;"
            )
            box_layout.addWidget(desc_lbl)
            c4.addWidget(box)

        # 등록 후 우클릭 메뉴 항목 설명
        menu_items_lbl = QLabel("📋 등록 후 우클릭 메뉴 항목:")
        menu_items_lbl.setStyleSheet(
            f"color: {C['text_dim']}; font-weight: bold; font-size: 12px; margin-top: 4px;"
        )
        c4.addWidget(menu_items_lbl)

        menu_items = [
            ("압축하기 (.ultz)",    "선택 파일을 ULTZ 형식으로 압축"),
            ("여기에 풀기",          "현재 폴더에 바로 압축 해제"),
            ("폴더 선택 후 풀기...", "대상 폴더를 선택하여 압축 해제"),
            ("UltraCompressor 열기","선택 파일과 함께 프로그램 실행"),
        ]
        for item, desc in menu_items:
            row = QHBoxLayout()
            i_lbl = QLabel(f"  ▸ {item}")
            i_lbl.setFixedWidth(180)
            i_lbl.setStyleSheet(
                f"color: {C['success']}; font-size: 11px; font-weight: bold;"
            )
            d_lbl = QLabel(f"— {desc}")
            d_lbl.setWordWrap(True)
            d_lbl.setStyleSheet(f"color: {C['text_dim']}; font-size: 11px;")
            row.addWidget(i_lbl)
            row.addWidget(d_lbl, stretch=1)
            c4.addLayout(row)

        quick_btn = QPushButton("✅  지금 바로 우클릭 메뉴 등록하기")
        quick_btn.setObjectName("btn_blue")
        quick_btn.setFixedHeight(36)
        quick_btn.clicked.connect(self._register_menu)
        c4.addWidget(quick_btn)
        sec4.set_content_layout(c4)
        layout.addWidget(sec4)

        # ── 섹션 5: 암호화 & 보안 ────────────────────────────
        sec5 = CollapsibleSection("🔒  암호화 & 보안 기능")
        c5   = QVBoxLayout()
        c5.setContentsMargins(14, 10, 14, 12)
        c5.setSpacing(6)

        security_items = [
            ("AES-256-GCM",
             "군사급 인증 암호화 — 암호화와 무결성 검증 동시 수행"),
            ("Argon2id KDF",
             "메모리 집약적 키 파생 — GPU/ASIC 브루트포스 공격 불가"),
            ("PBKDF2-SHA256",
             "Argon2id 미설치 시 자동 사용 (600,000 라운드)"),
            ("비밀번호 강도 측정",
             "입력 즉시 엔트로피(bits) 계산 + 색상 강도 표시"),
            ("DoD 7패스 안전 삭제",
             "DoD 5220.22-M 규격 7회 덮어쓰기 — 포렌식 복구 불가능"),
        ]
        for feat, desc in security_items:
            row = QHBoxLayout()
            f_lbl = QLabel(f"🔑 {feat}")
            f_lbl.setFixedWidth(160)
            f_lbl.setStyleSheet(
                f"color: {C['warning']}; font-weight: bold; font-size: 12px;"
            )
            d_lbl = QLabel(desc)
            d_lbl.setWordWrap(True)
            d_lbl.setStyleSheet(f"color: {C['text']}; font-size: 12px;")
            row.addWidget(f_lbl)
            row.addWidget(d_lbl, stretch=1)
            c5.addLayout(row)

        tip = QLabel(
            "💡 팁: 비밀번호는 대소문자+숫자+특수문자 조합 16자 이상을 권장합니다.\n"
            "     강도 표시가 '매우 강함(초록)'이 될 때까지 입력하세요."
        )
        tip.setWordWrap(True)
        tip.setStyleSheet(
            f"color: {C['success']}; font-size: 11px; "
            f"background: {C['bg_card']}; border-radius: 4px; padding: 6px 8px; margin-top: 4px;"
        )
        c5.addWidget(tip)
        sec5.set_content_layout(c5)
        layout.addWidget(sec5)

        # ── 섹션 6: 단축키 ────────────────────────────────────
        sec6 = CollapsibleSection("⌨️  단축키 목록")
        c6   = QGridLayout()
        c6.setContentsMargins(14, 10, 14, 12)
        c6.setColumnStretch(1, 1)
        c6.setVerticalSpacing(6)
        c6.setHorizontalSpacing(20)

        shortcuts = [
            ("Ctrl + O",     "파일 추가"),
            ("Ctrl + Enter", "압축 시작"),
            ("Ctrl + E",     "압축 해제 탭으로 이동"),
            ("Ctrl + T",     "도구 탭으로 이동"),
            ("Esc",          "작업 취소"),
            ("F1",           "가이드 탭으로 이동"),
            ("F5",           "파일 목록 새로고침"),
            ("Delete",       "선택 파일 목록에서 제거"),
        ]
        for i, (key, desc) in enumerate(shortcuts):
            key_lbl = QLabel(key)
            key_lbl.setStyleSheet(f"""
                background: {C['bg_card']};
                border: 1px solid {C['border']};
                border-radius: 4px;
                color: {C['accent']};
                font-family: Consolas, monospace;
                font-size: 11px;
                font-weight: bold;
                padding: 2px 8px;
                min-width: 110px;
            """)
            key_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            c6.addWidget(key_lbl, i, 0)
            desc_lbl = QLabel(desc)
            desc_lbl.setStyleSheet(f"color: {C['text']}; font-size: 12px;")
            c6.addWidget(desc_lbl, i, 1)
        sec6.set_content_layout(c6)
        layout.addWidget(sec6)

        # ── 섹션 7: 지원 포맷 ────────────────────────────────
        sec7 = CollapsibleSection("📦  지원 파일 포맷")
        c7   = QVBoxLayout()
        c7.setContentsMargins(14, 10, 14, 12)
        c7.setSpacing(8)

        fmt_grp = [
            ("생성 가능 (압축)",  C['success'],
             "ULTZ (전용 포맷)"),
            ("해제 가능",         C['accent'],
             "ZIP · 7Z · RAR · TAR · TAR.GZ · TAR.BZ2 · TAR.XZ\n"
             "GZ · BZ2 · XZ · ZSTD · ALZ · EGG · ULTZ"),
            ("7Z 지원",           C['text_dim'],
             "py7zr 설치 필요: pip install py7zr"),
            ("RAR 지원",          C['text_dim'],
             "rarfile 설치 필요: pip install rarfile"),
            ("Zstd 지원",         C['text_dim'],
             "zstandard 설치 필요: pip install zstandard  ← 최고 속도!"),
        ]
        for label, color, desc in fmt_grp:
            row = QHBoxLayout()
            l_lbl = QLabel(f"• {label}")
            l_lbl.setFixedWidth(130)
            l_lbl.setStyleSheet(
                f"color: {color}; font-weight: bold; font-size: 12px;"
            )
            d_lbl = QLabel(desc)
            d_lbl.setWordWrap(True)
            d_lbl.setStyleSheet(f"color: {C['text']}; font-size: 12px;")
            row.addWidget(l_lbl)
            row.addWidget(d_lbl, stretch=1)
            c7.addLayout(row)
        sec7.set_content_layout(c7)
        layout.addWidget(sec7)

        # ── 섹션 8: 문제 해결 ────────────────────────────────
        sec8 = CollapsibleSection("🔧  자주 묻는 문제 (FAQ)")
        c8   = QVBoxLayout()
        c8.setContentsMargins(14, 10, 14, 12)
        c8.setSpacing(8)

        faqs = [
            ("Q. 우클릭 메뉴가 나타나지 않아요",
             "A. '🔧 도구' 탭 → '✅ 메뉴 등록' 클릭 → UAC 팝업에서 '예' 선택\n"
             "   또는 register_menu.bat 을 마우스 우클릭 → '관리자 권한으로 실행'"),
            ("Q. Zstd 알고리즘이 목록에 없어요",
             "A. CMD에서 실행: pip install zstandard\n"
             "   설치 후 프로그램을 재시작하면 자동으로 나타납니다."),
            ("Q. 7Z / RAR 파일이 열리지 않아요",
             "A. pip install py7zr rarfile 명령으로 라이브러리를 설치하세요."),
            ("Q. 암호화 파일 해제 시 '복호화 실패' 오류",
             "A. 비밀번호를 정확히 입력했는지 확인하세요. 대소문자를 구분합니다."),
            ("Q. 매우 큰 파일(수십 GB) 압축 시 느려요",
             "A. 설정 탭에서 스레드 수를 늘리거나 청크 크기를 32MB로 변경하세요.\n"
             "   또는 '분할 크기'를 설정하여 파일을 나눠 처리하세요."),
            ("Q. GUI가 작게 보이거나 글씨가 흐려요",
             "A. Windows 디스플레이 설정에서 배율을 100%~125%로 맞추거나\n"
             "   install.bat 을 다시 실행하여 PyQt6 를 최신 버전으로 업그레이드하세요."),
        ]
        for q, a in faqs:
            faq_box = QFrame()
            faq_box.setStyleSheet(f"""
                QFrame {{
                    background: {C['bg_card']};
                    border: 1px solid {C['border']};
                    border-left: 3px solid {C['accent']};
                    border-radius: 4px;
                }}
            """)
            faq_inner = QVBoxLayout(faq_box)
            faq_inner.setContentsMargins(10, 6, 10, 8)
            faq_inner.setSpacing(4)
            q_lbl = QLabel(q)
            q_lbl.setStyleSheet(
                f"color: {C['text']}; font-weight: bold; font-size: 12px; border: none;"
            )
            faq_inner.addWidget(q_lbl)
            a_lbl = QLabel(a)
            a_lbl.setWordWrap(True)
            a_lbl.setStyleSheet(
                f"color: {C['text_dim']}; font-size: 11px; border: none;"
            )
            faq_inner.addWidget(a_lbl)
            c8.addWidget(faq_box)
        sec8.set_content_layout(c8)
        layout.addWidget(sec8)

        layout.addStretch()
        scroll.setWidget(inner)

        outer = QVBoxLayout(w)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        return w

    # ── 정보 탭 ──────────────────────────────────────────────
    def _build_about_tab(self) -> QWidget:
        w = QWidget()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        inner = QWidget()
        layout = QVBoxLayout(inner)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        layout.addWidget(_label("⚡ UltraCompressor v3.0", C['text'], 18, bold=True))
        layout.addWidget(_label("최고성능 압축 프로그램", C['text_dim'], 12))
        layout.addWidget(_sep())

        features = [
            ("🗜 압축 엔진",    "Zstd Level 22 + LZMA2 Ultra 듀얼 엔진"),
            ("⚡ 멀티코어",     "ThreadPoolExecutor 병렬처리 (최대 16코어)"),
            ("💾 메모리 I/O",  "mmap 메모리맵 + 16MB 청크 스트리밍"),
            ("🔒 암호화",       "AES-256-GCM + Argon2id KDF"),
            ("📊 AI 분석",      "Shannon 엔트로피 기반 최적 알고리즘 추천"),
            ("📦 포맷 지원",    "ZIP · 7Z · RAR · TAR · GZ · BZ2 · XZ · ZSTD · ALZ · EGG · ULTZ"),
            ("🪄 분할 압축",   "대용량 파일 분할 + Reed-Solomon 복구"),
            ("🔥 안전 삭제",   "DoD 5220.22-M 7패스 덮어쓰기"),
            ("✅ 체크섬",       "CRC32 · MD5 · SHA256 · SHA512"),
            ("🖱 우클릭 메뉴", "Windows 탐색기 통합 (자동 등록)"),
        ]

        feat_grid = QGridLayout()
        feat_grid.setColumnStretch(1, 1)
        feat_grid.setVerticalSpacing(6)
        feat_grid.setHorizontalSpacing(12)
        for i, (feat, desc) in enumerate(features):
            feat_lbl = _label(feat, C['accent'], 12, bold=True)
            feat_lbl.setFixedWidth(130)
            desc_lbl = _label(desc, C['text'], 12, wrap=True)
            feat_grid.addWidget(feat_lbl, i, 0)
            feat_grid.addWidget(desc_lbl, i, 1)

        feat_w = QWidget()
        feat_w.setLayout(feat_grid)
        layout.addWidget(feat_w)

        layout.addWidget(_sep())

        # 라이브러리 상태
        try:
            from core.compressor import get_engine_info
            info = get_engine_info()
            status_items = [
                ("Zstd",   '✅ 설치됨' if info['zstd_available'] else '❌ 미설치 (pip install zstandard)'),
                ("CPU",    f"{info['cpu_cores']}코어"),
                ("스레드", f"{info['recommended_threads']}개 권장"),
                ("청크",   f"{info['chunk_size_mb']} MB"),
            ]
            status_layout = QHBoxLayout()
            status_layout.setSpacing(16)
            for key, val in status_items:
                item_w = QWidget()
                item_layout = QVBoxLayout(item_w)
                item_layout.setContentsMargins(0, 0, 0, 0)
                item_layout.setSpacing(2)
                item_layout.addWidget(_label(key, C['text_dim'], 10))
                item_layout.addWidget(_label(val, C['text'], 11, bold=True))
                status_layout.addWidget(item_w)
            status_layout.addStretch()
            layout.addLayout(status_layout)
        except Exception:
            pass

        layout.addStretch()
        scroll.setWidget(inner)

        outer = QVBoxLayout(w)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        return w

    # ── 진행 영역 ────────────────────────────────────────────
    def _build_progress_area(self) -> QWidget:
        w = QWidget()
        w.setFixedHeight(200)
        layout = QVBoxLayout(w)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        # 진행 바 + 취소 버튼
        bar_row = QHBoxLayout()
        bar_row.setSpacing(8)
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(14)
        self.progress_bar.setValue(0)
        bar_row.addWidget(self.progress_bar, stretch=1)

        self.cancel_btn = QPushButton("⏹ 중단")
        self.cancel_btn.setObjectName("btn_red")
        self.cancel_btn.setFixedSize(72, 28)
        self.cancel_btn.setEnabled(False)
        bar_row.addWidget(self.cancel_btn)
        layout.addLayout(bar_row)

        # 속도 / 퍼센트 / ETA
        stats_row = QHBoxLayout()
        stats_row.setSpacing(0)
        self.speed_label   = QLabel("속도: --")
        self.speed_label.setFixedWidth(130)
        self.speed_label.setStyleSheet(f"color: {C['text_dim']}; font-size: 11px;")
        self.percent_label = QLabel("")
        self.percent_label.setFixedWidth(50)
        self.percent_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.percent_label.setStyleSheet(
            f"color: {C['accent']}; font-size: 12px; font-weight: bold;"
        )
        self.eta_label     = QLabel("남은 시간: --")
        self.eta_label.setFixedWidth(130)
        self.eta_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.eta_label.setStyleSheet(f"color: {C['text_dim']}; font-size: 11px;")
        stats_row.addWidget(self.speed_label)
        stats_row.addStretch()
        stats_row.addWidget(self.percent_label)
        stats_row.addStretch()
        stats_row.addWidget(self.eta_label)
        layout.addLayout(stats_row)

        # 속도 그래프 + 로그
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(6)
        splitter.setStyleSheet(
            "QSplitter::handle { background: #30363d; border-radius: 3px; }"
        )

        self.speed_graph = SpeedGraphWidget()
        self.speed_graph.setMinimumWidth(200)
        splitter.addWidget(self.speed_graph)

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setPlaceholderText("작업 로그...")
        self.log_text.setFont(QFont("Consolas", 10))
        self.log_text.setMinimumWidth(180)
        splitter.addWidget(self.log_text)

        splitter.setSizes([480, 280])
        layout.addWidget(splitter, stretch=1)
        return w

    def _build_statusbar(self):
        sb = QStatusBar()
        self.setStatusBar(sb)
        self._sb_label = QLabel("준비")
        self._sb_label.setMinimumWidth(200)
        sb.addWidget(self._sb_label, 1)

    # ────────────────────────────────────────────────────────
    # 단축키 설정
    # ────────────────────────────────────────────────────────
    def _setup_shortcuts(self):
        from PyQt6.QtGui import QShortcut
        QShortcut(QKeySequence("Ctrl+O"),     self, self._add_files)
        QShortcut(QKeySequence("Ctrl+Return"),self, self._start_compress)
        QShortcut(QKeySequence("Ctrl+E"),     self,
                  lambda: self.tabs.setCurrentIndex(1))
        QShortcut(QKeySequence("Ctrl+T"),     self,
                  lambda: self.tabs.setCurrentIndex(2))
        QShortcut(QKeySequence("F1"),         self,
                  lambda: self.tabs.setCurrentIndex(4))
        QShortcut(QKeySequence("Escape"),     self, self._cancel_task)
        QShortcut(QKeySequence("Delete"),     self, self._remove_selected)
        QShortcut(QKeySequence("F5"),         self, self._refresh_list)

    # ────────────────────────────────────────────────────────
    # 시그널 연결
    # ────────────────────────────────────────────────────────
    def _connect_signals(self):
        self.drop_zone.files_dropped.connect(self._on_files_dropped)
        self.extract_drop.files_dropped.connect(self._on_extract_files_dropped)

        self.add_file_btn.clicked.connect(self._add_files)
        self.add_dir_btn.clicked.connect(self._add_dir)
        self.clear_btn.clicked.connect(self._clear_files)
        self.browse_out_btn.clicked.connect(self._browse_output)

        self.compress_btn.clicked.connect(self._start_compress)

        self.extract_browse_btn.clicked.connect(self._browse_extract)
        self.extract_out_browse.clicked.connect(self._browse_extract_out)
        self.extract_btn.clicked.connect(self._start_extract)
        self.preview_btn.clicked.connect(self._preview_archive)

        self.cs_browse_btn.clicked.connect(self._browse_checksum)
        self.cs_calc_btn.clicked.connect(self._calc_checksum)
        self.wipe_browse_btn.clicked.connect(self._browse_wipe)
        self.wipe_btn.clicked.connect(self._start_wipe)
        self.reg_menu_btn.clicked.connect(self._register_menu)
        self.unreg_menu_btn.clicked.connect(self._unregister_menu)
        self.open_reg_btn.clicked.connect(self._open_reg_file)

        self.cancel_btn.clicked.connect(self._cancel_task)

    # ────────────────────────────────────────────────────────
    # 이벤트 핸들러
    # ────────────────────────────────────────────────────────
    def _on_files_dropped(self, paths: List[str]):
        self._add_to_list(paths)

    def _on_extract_files_dropped(self, paths: List[str]):
        if paths:
            self.extract_path_edit.setText(paths[0])

    def _add_files(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "파일 선택", filter="모든 파일 (*.*)"
        )
        self._add_to_list(paths)

    def _add_dir(self):
        d = QFileDialog.getExistingDirectory(self, "폴더 선택")
        if d:
            self._add_to_list([d])

    def _add_to_list(self, paths: List[str]):
        for p in paths:
            if p not in self._input_paths:
                self._input_paths.append(p)
                name = Path(p).name
                icon = '📁' if Path(p).is_dir() else '📄'
                item = QListWidgetItem(f"{icon} {name}")
                item.setData(Qt.ItemDataRole.UserRole, p)
                item.setToolTip(p)   # 전체 경로는 툴팁으로
                self.file_list.addItem(item)
        self._update_ui_state()
        self._trigger_analysis()

    def _clear_files(self):
        self._input_paths.clear()
        self.file_list.clear()
        self.drop_zone.set_files([])
        self._update_ui_state()

    def _remove_selected(self):
        for item in self.file_list.selectedItems():
            path = item.data(Qt.ItemDataRole.UserRole)
            self._input_paths = [p for p in self._input_paths if p != path]
            self.file_list.takeItem(self.file_list.row(item))
        self._update_ui_state()

    def _refresh_list(self):
        # 존재하지 않는 파일 제거
        valid = [p for p in self._input_paths if Path(p).exists()]
        removed = len(self._input_paths) - len(valid)
        if removed:
            self._input_paths = valid
            self.file_list.clear()
            for p in valid:
                name = Path(p).name
                icon = '📁' if Path(p).is_dir() else '📄'
                item = QListWidgetItem(f"{icon} {name}")
                item.setData(Qt.ItemDataRole.UserRole, p)
                item.setToolTip(p)
                self.file_list.addItem(item)
            self._log(f"♻ 목록 새로고침: {removed}개 없는 파일 제거됨")
            self._update_ui_state()

    def _file_list_menu(self, pos):
        item = self.file_list.itemAt(pos)
        if not item:
            return
        menu = QMenu(self)
        menu.setStyleSheet(f"""
            QMenu {{
                background: {C['bg_alt']}; border: 1px solid {C['border']};
                border-radius: 6px; padding: 4px;
            }}
            QMenu::item {{ padding: 6px 20px; color: {C['text']}; border-radius: 4px; }}
            QMenu::item:selected {{ background: {C['bg_card']}; }}
        """)
        rm_act   = menu.addAction("❌  목록에서 제거")
        open_act = menu.addAction("📂  파일 위치 열기")
        act = menu.exec(self.file_list.mapToGlobal(pos))
        path = item.data(Qt.ItemDataRole.UserRole)
        if act == rm_act:
            self._input_paths = [p for p in self._input_paths if p != path]
            self.file_list.takeItem(self.file_list.row(item))
            self._update_ui_state()
        elif act == open_act:
            import subprocess
            try:
                subprocess.Popen(["explorer", "/select,", path])
            except Exception:
                pass

    def _browse_output(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "출력 파일 저장",
            filter="UltraCompressor (*.ultz);;모든 파일 (*.*)"
        )
        if path:
            self.output_edit.setText(path)

    def _browse_extract(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "압축 파일 선택",
            filter=(
                "압축 파일 (*.zip *.7z *.rar *.tar *.gz *.bz2 *.xz "
                "*.zst *.ultz *.alz *.egg);;"
                "모든 파일 (*.*)"
            )
        )
        if path:
            self.extract_path_edit.setText(path)

    def _browse_extract_out(self):
        d = QFileDialog.getExistingDirectory(self, "출력 폴더")
        if d:
            self.extract_out_edit.setText(d)

    def _browse_checksum(self):
        path, _ = QFileDialog.getOpenFileName(self, "파일 선택")
        if path:
            self.cs_path_edit.setText(path)

    def _browse_wipe(self):
        path, _ = QFileDialog.getOpenFileName(self, "삭제할 파일 선택")
        if path:
            self.wipe_path_edit.setText(path)

    # ────────────────────────────────────────────────────────
    # 압축 실행
    # ────────────────────────────────────────────────────────
    def _start_compress(self):
        if not self._input_paths:
            QMessageBox.warning(self, "알림", "압축할 파일/폴더를 선택하세요")
            return

        algo_map = {
            0: "auto", 1: "zstd", 2: "zstd",
            3: "lzma",  4: "gzip", 5: "bz2", 6: "store",
        }
        algo_idx = self.algo_combo.currentIndex()
        algo     = algo_map.get(algo_idx, "auto")
        level    = 22 if algo_idx == 1 else 19

        output = self.output_edit.text().strip()
        if not output:
            base   = Path(self._input_paths[0])
            output = str(base.parent / (base.name + ".ultz"))

        password  = self.pw_widget.get_password_bytes()
        solid     = self.solid_check.isChecked()
        split_mb  = self.split_spin.value()

        self._log(f"압축 시작: {len(self._input_paths)}개 → {Path(output).name}")
        self._log(
            f"알고리즘: {algo}  레벨: {level}  솔리드: {solid}  "
            f"암호화: {'예' if password else '아니오'}"
        )

        worker = CompressionWorker(
            input_paths=self._input_paths,
            output_path=output,
            algorithm=algo,
            level=level,
            password=password,
            solid=solid,
            split_mb=split_mb,
        )
        self._run_worker(worker)

    # ────────────────────────────────────────────────────────
    # 압축 해제 실행
    # ────────────────────────────────────────────────────────
    def _start_extract(self):
        arch = self.extract_path_edit.text().strip()
        if not arch or not Path(arch).exists():
            QMessageBox.warning(self, "알림", "유효한 압축 파일을 선택하세요")
            return

        out = self.extract_out_edit.text().strip()
        if not out:
            out = str(Path(arch).parent / Path(arch).stem)

        password = self.extract_pw_widget.get_password_bytes()
        self._log(f"압축 해제: {Path(arch).name} → {out}")

        worker = DecompressionWorker(
            archive_path=arch, output_dir=out, password=password
        )
        self._run_worker(worker)

    def _preview_archive(self):
        arch = self.extract_path_edit.text().strip()
        if not arch or not Path(arch).exists():
            QMessageBox.warning(self, "알림", "압축 파일을 먼저 선택하세요")
            return
        password = self.extract_pw_widget.get_password_bytes()
        try:
            from gui.preview_dialog import ArchivePreviewDialog
            dlg = ArchivePreviewDialog(arch, password, self)
            dlg.exec()
        except Exception as e:
            QMessageBox.critical(self, "오류", str(e))

    # ────────────────────────────────────────────────────────
    # 도구 기능
    # ────────────────────────────────────────────────────────
    def _calc_checksum(self):
        path = self.cs_path_edit.text().strip()
        if not path or not Path(path).exists():
            QMessageBox.warning(self, "알림", "파일을 선택하세요")
            return
        algos = []
        if self.cs_crc32.isChecked():  algos.append("crc32")
        if self.cs_md5.isChecked():    algos.append("md5")
        if self.cs_sha256.isChecked(): algos.append("sha256")
        if self.cs_sha512.isChecked(): algos.append("sha512")

        self.cs_result.setPlainText("계산 중...")
        try:
            from core.checksum import ChecksumVerifier
            cv     = ChecksumVerifier()
            result = cv.compute(path, algos)
            lines  = [f"{k.upper():8s}: {v}" for k, v in result.items()]
            self.cs_result.setPlainText(
                f"{Path(path).name}\n" + "\n".join(lines)
            )
        except Exception as e:
            self.cs_result.setPlainText(f"오류: {e}")

    def _start_wipe(self):
        path = self.wipe_path_edit.text().strip()
        if not path or not Path(path).exists():
            QMessageBox.warning(self, "알림", "삭제할 파일을 선택하세요")
            return
        reply = QMessageBox.question(
            self, "경고",
            f"'{Path(path).name}'\n\nDoD 7패스 안전 삭제를 실행하시겠습니까?\n복구 불가능합니다!",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        worker = WipeWorker(paths=[path])
        worker.finished.connect(
            lambda ok, msg: (
                QMessageBox.information(self, "완료", msg) if ok
                else QMessageBox.critical(self, "오류", msg)
            )
        )
        worker.start()
        self._log(f"안전 삭제 시작: {path}")

    def _register_menu(self):
        self.reg_status_lbl.setText("등록 중...")
        try:
            from utils.registry import register_menu
            ok, msg, reg_path = register_menu()
            self.reg_status_lbl.setText(
                msg.replace('\n', '  ')[:80]
            )
            if ok:
                self.reg_status_lbl.setStyleSheet(
                    f"color: {C['success']}; font-size: 11px;"
                )
                QMessageBox.information(self, "완료", msg)
            else:
                self.reg_status_lbl.setStyleSheet(
                    f"color: {C['warning']}; font-size: 11px;"
                )
                QMessageBox.warning(self, "안내", msg)
        except Exception as e:
            QMessageBox.critical(self, "오류", str(e))

    def _unregister_menu(self):
        reply = QMessageBox.question(
            self, "확인",
            "우클릭 메뉴를 제거하시겠습니까?\n(관리자 권한이 필요합니다)",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            from utils.registry import unregister_menu
            ok, msg, _ = unregister_menu()
            if ok:
                QMessageBox.information(self, "완료", msg)
            else:
                QMessageBox.warning(self, "안내", msg)
        except Exception as e:
            QMessageBox.critical(self, "오류", str(e))

    def _open_reg_file(self):
        """register_menu.reg 파일 생성 후 탐색기에서 열기"""
        try:
            from utils.registry import (
                register_menu, generate_reg_content,
                find_python, find_app_dir
            )
            import subprocess
            app_dir    = find_app_dir()
            python_exe = find_python()
            reg_path   = Path(app_dir) / "register_menu.reg"
            content    = generate_reg_content(app_dir, python_exe)
            reg_path.write_text(content, encoding="utf-16")
            subprocess.Popen(["explorer", "/select,", str(reg_path)])
            self._log(f"register_menu.reg 생성됨: {reg_path}")
        except Exception as e:
            QMessageBox.critical(self, "오류", str(e))

    # ────────────────────────────────────────────────────────
    # 워커 관리
    # ────────────────────────────────────────────────────────
    def _run_worker(self, worker: QThread):
        if self._current_worker and self._current_worker.isRunning():
            QMessageBox.warning(self, "알림", "현재 작업이 진행 중입니다")
            return
        self._current_worker    = worker
        self._compress_start_time = time.monotonic()
        self.speed_graph.reset()
        self.speed_graph.start()

        if hasattr(worker, 'progress'):
            worker.progress.connect(self._on_progress)
        if hasattr(worker, 'speed'):
            worker.speed.connect(self._on_speed)
        if hasattr(worker, 'finished'):
            worker.finished.connect(self._on_finished)
        if hasattr(worker, 'log'):
            worker.log.connect(self._log)

        self._set_busy(True)
        worker.start()

    def _cancel_task(self):
        if self._current_worker:
            if hasattr(self._current_worker, 'cancel'):
                self._current_worker.cancel()
            self._log("⏹ 작업 취소 요청됨")

    @pyqtSlot(int, int, str)
    def _on_progress(self, processed: int, total: int, current_file: str):
        if total > 0:
            pct = int(processed / total * 100)
            self.progress_bar.setValue(pct)
            self.percent_label.setText(f"{pct}%")

            elapsed = time.monotonic() - self._compress_start_time
            if processed > 0 and elapsed > 0:
                rate   = processed / elapsed
                remain = (total - processed) / max(rate, 1)
                m, s   = divmod(int(remain), 60)
                self.eta_label.setText(f"남은: {m}분 {s:02d}초")

        if current_file:
            # 상태바에 말줄임 처리
            fm     = QFontMetrics(self._sb_label.font())
            max_w  = max(200, self._sb_label.width() - 20)
            elided = fm.elidedText(
                f"처리 중: {current_file}",
                Qt.TextElideMode.ElideMiddle, max_w
            )
            self._sb_label.setText(elided)
            self._sb_label.setToolTip(f"처리 중: {current_file}")

    @pyqtSlot(float)
    def _on_speed(self, speed: float):
        self.speed_label.setText(f"속도: {speed:.1f} MB/s")
        self.speed_graph.add_speed(speed)

    @pyqtSlot(bool, str, object)
    def _on_finished(self, success: bool, message: str, result):
        self.speed_graph.stop()
        self._set_busy(False)
        self.progress_bar.setValue(100 if success else 0)

        elapsed = time.monotonic() - self._compress_start_time

        if success:
            self._log(f"✅ {message}")
            self._sb_label.setText(f"완료 ({elapsed:.1f}초)")
            self._set_status_pill("완료", C['success'])

            if hasattr(result, 'original_size') and result.original_size > 0:
                self._log(
                    f"   {result.original_size/1024/1024:.1f} MB  →  "
                    f"{result.compressed_size/1024/1024:.1f} MB  "
                    f"({result.ratio_pct:.1f}% 절감)  "
                    f"{result.speed_mbps:.1f} MB/s"
                )

            if (hasattr(self, 'wipe_src_check') and
                    self.wipe_src_check.isChecked() and
                    hasattr(result, 'output_path')):
                for p in self._input_paths:
                    if Path(p).is_file():
                        try:
                            from core.crypto import SecureWiper
                            SecureWiper().wipe_file(p)
                            self._log(f"   안전 삭제: {Path(p).name}")
                        except Exception as e:
                            self._log(f"   삭제 실패: {e}")
        else:
            self._log(f"❌ {message}")
            self._sb_label.setText("오류 발생")
            self._set_status_pill("오류", C['error'])

        self._current_worker = None

    # ────────────────────────────────────────────────────────
    # AI 분석
    # ────────────────────────────────────────────────────────
    def _trigger_analysis(self):
        if not self._input_paths:
            return
        worker = AnalysisWorker(self._input_paths)
        worker.analysis_done.connect(self._on_analysis_done)
        worker.error.connect(lambda e: None)
        worker.start()

    @pyqtSlot(dict)
    def _on_analysis_done(self, result: dict):
        algo  = result.get("algorithm", "auto")
        lvl   = result.get("level", 19)
        solid = result.get("solid", False)
        note  = result.get("note", "")
        msg   = (
            f"🤖 AI 추천: <b>{algo}</b> Lv{lvl}"
            f"{'  솔리드 권장' if solid else ''}  |  {note}"
        )
        self.ai_label.setText(msg)
        self.ai_label.setStyleSheet(
            f"background-color: {C['bg_card']}; border: 1px solid {C['accent']}; "
            f"border-radius: 6px; padding: 6px 10px; "
            f"color: {C['accent']}; font-size: 12px;"
        )

    # ────────────────────────────────────────────────────────
    # UI 상태 관리
    # ────────────────────────────────────────────────────────
    def _update_ui_state(self):
        has_files = bool(self._input_paths)
        self.compress_btn.setEnabled(has_files)
        self.clear_btn.setEnabled(has_files)
        # 파일 수 표시
        cnt = len(self._input_paths)
        self._sb_label.setText(
            f"파일 {cnt}개 선택됨" if cnt else "준비"
        )

    def _set_busy(self, busy: bool):
        self.compress_btn.setEnabled(not busy)
        self.extract_btn.setEnabled(not busy)
        self.cancel_btn.setEnabled(busy)
        if busy:
            self._set_status_pill("작업 중", C['warning'])
        else:
            self._update_ui_state()
            self._set_status_pill("대기 중", C['text_dim'])

    def _set_status_pill(self, text: str, color: str):
        self._status_pill.setText(text)
        self._status_pill.setStyleSheet(f"""
            background-color: {C['bg_card']};
            border: 1px solid {color};
            border-radius: 12px;
            padding: 2px 12px;
            color: {color};
            font-size: 11px;
        """)

    def _log(self, msg: str):
        t = time.strftime("%H:%M:%S")
        self.log_text.append(f"[{t}] {msg}")
        from PyQt6.QtGui import QTextCursor
        cursor = self.log_text.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self.log_text.setTextCursor(cursor)

    # ────────────────────────────────────────────────────────
    # 드래그앤드롭 (메인 윈도우 레벨)
    # ────────────────────────────────────────────────────────
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        paths = [u.toLocalFile() for u in event.mimeData().urls()
                 if u.toLocalFile()]
        if paths:
            self._add_to_list(paths)

    # ────────────────────────────────────────────────────────
    # CLI 파일 처리
    # ────────────────────────────────────────────────────────
    def open_files_from_args(self, paths: List[str]):
        archives = [p for p in paths if Path(p).suffix.lower() in {
            '.zip', '.7z', '.rar', '.tar', '.gz', '.bz2', '.xz',
            '.zst', '.ultz', '.alz', '.egg', '.tbz2', '.txz', '.tgz',
        }]
        others = [p for p in paths if p not in archives]
        if archives:
            self.tabs.setCurrentIndex(1)
            self.extract_path_edit.setText(archives[0])
        if others:
            self.tabs.setCurrentIndex(0)
            self._add_to_list(others)

    # ────────────────────────────────────────────────────────
    # 창 크기 변경 시 상태바 텍스트 갱신
    # ────────────────────────────────────────────────────────
    def resizeEvent(self, event):
        super().resizeEvent(event)
        # 상태바 텍스트 재렌더링 (말줄임 업데이트)
        if hasattr(self, '_sb_label'):
            txt = self._sb_label.toolTip() or self._sb_label.text()
            if txt:
                fm    = QFontMetrics(self._sb_label.font())
                max_w = max(200, self._sb_label.width() - 10)
                self._sb_label.setText(
                    fm.elidedText(txt, Qt.TextElideMode.ElideRight, max_w)
                )
