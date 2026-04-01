"""
UltraCompressor v3.0 - 비밀번호 강도 위젯
실시간 강도 측정 + 시각적 피드백
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QProgressBar, QFrame,
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QColor


class PasswordWidget(QWidget):
    """
    비밀번호 입력 + 강도 측정 위젯
    시그널: password_changed(str)
    """
    password_changed = pyqtSignal(str)

    STRENGTH_COLORS = {
        "매우 강함": "#3fb950",
        "강함":      "#58a6ff",
        "보통":      "#d29922",
        "약함":      "#f0883e",
        "매우 약함": "#f85149",
        "":          "#30363d",
    }

    def __init__(self, parent=None, label: str = "비밀번호"):
        super().__init__(parent)
        self._build_ui(label)
        self._timer = QTimer()
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._analyze)

    def _build_ui(self, label: str):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        # 입력 행
        row = QHBoxLayout()
        self.label = QLabel(label)
        self.label.setStyleSheet("color: #8b949e; font-size: 12px;")
        row.addWidget(self.label)
        row.addStretch()

        self.strength_label = QLabel("")
        self.strength_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.strength_label.setStyleSheet("color: #8b949e; font-size: 11px;")
        row.addWidget(self.strength_label)
        layout.addLayout(row)

        # 비밀번호 입력
        input_row = QHBoxLayout()
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_edit.setPlaceholderText("비밀번호 입력...")
        self.password_edit.setStyleSheet("""
            QLineEdit {
                background-color: #21262d;
                border: 1px solid #30363d;
                border-radius: 6px;
                padding: 8px 12px;
                color: #e6edf3;
                font-size: 13px;
            }
            QLineEdit:focus {
                border-color: #58a6ff;
            }
        """)
        self.password_edit.textChanged.connect(self._on_text_changed)
        input_row.addWidget(self.password_edit)

        self.toggle_btn = QPushButton("👁")
        self.toggle_btn.setFixedSize(36, 36)
        self.toggle_btn.setStyleSheet("""
            QPushButton {
                background: #21262d;
                border: 1px solid #30363d;
                border-radius: 6px;
                color: #8b949e;
                font-size: 14px;
            }
            QPushButton:hover { background: #30363d; }
        """)
        self.toggle_btn.clicked.connect(self._toggle_echo)
        input_row.addWidget(self.toggle_btn)
        layout.addLayout(input_row)

        # 강도 막대
        self.strength_bar = QProgressBar()
        self.strength_bar.setRange(0, 100)
        self.strength_bar.setValue(0)
        self.strength_bar.setTextVisible(False)
        self.strength_bar.setFixedHeight(4)
        self.strength_bar.setStyleSheet("""
            QProgressBar {
                background-color: #21262d;
                border: none;
                border-radius: 2px;
            }
            QProgressBar::chunk {
                border-radius: 2px;
                background-color: #30363d;
            }
        """)
        layout.addWidget(self.strength_bar)

        # 피드백
        self.feedback_label = QLabel("")
        self.feedback_label.setStyleSheet(
            "color: #8b949e; font-size: 11px;"
        )
        self.feedback_label.setWordWrap(True)
        layout.addWidget(self.feedback_label)

    def _on_text_changed(self, text: str):
        self._timer.start(300)  # 300ms 디바운스
        self.password_changed.emit(text)

    def _toggle_echo(self):
        if self.password_edit.echoMode() == QLineEdit.EchoMode.Password:
            self.password_edit.setEchoMode(QLineEdit.EchoMode.Normal)
            self.toggle_btn.setText("🙈")
        else:
            self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
            self.toggle_btn.setText("👁")

    def _analyze(self):
        pw = self.password_edit.text()
        if not pw:
            self.strength_bar.setValue(0)
            self.strength_label.setText("")
            self.feedback_label.setText("")
            self._set_bar_color("#30363d")
            return

        try:
            from core.crypto import measure_password_strength
            result = measure_password_strength(pw)
        except Exception:
            return

        score   = result["score"]
        level   = result["level"]
        feedback = " · ".join(result["feedback"][:2])
        entropy  = result.get("entropy_bits", 0)

        self.strength_bar.setValue(score)
        self.strength_label.setText(
            f"{level}  (엔트로피: {entropy:.0f} bits)"
        )
        self.feedback_label.setText(feedback)

        color = self.STRENGTH_COLORS.get(level, "#30363d")
        self._set_bar_color(color)
        self.strength_label.setStyleSheet(
            f"color: {color}; font-size: 11px;"
        )

    def _set_bar_color(self, color: str):
        self.strength_bar.setStyleSheet(f"""
            QProgressBar {{
                background-color: #21262d;
                border: none;
                border-radius: 2px;
            }}
            QProgressBar::chunk {{
                border-radius: 2px;
                background-color: {color};
            }}
        """)

    def get_password(self) -> str:
        return self.password_edit.text()

    def get_password_bytes(self) -> Optional[bytes]:
        pw = self.password_edit.text()
        return pw.encode('utf-8') if pw else None

    def clear(self):
        self.password_edit.clear()

    def set_enabled(self, enabled: bool):
        self.password_edit.setEnabled(enabled)
        self.toggle_btn.setEnabled(enabled)


try:
    from typing import Optional
except ImportError:
    pass
