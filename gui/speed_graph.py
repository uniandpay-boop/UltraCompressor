"""
UltraCompressor v3.0 - 실시간 속도 그래프
pyqtgraph 기반 (없으면 QPainter fallback)
"""

import time
from collections import deque
from typing import Optional

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QHBoxLayout
from PyQt6.QtCore import Qt, QTimer, QRect, QPoint
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QPolygon

try:
    import pyqtgraph as pg
    HAS_PYQTGRAPH = True
except ImportError:
    HAS_PYQTGRAPH = False

MAX_POINTS  = 120   # 2분 데이터 (1초 간격)


class SpeedGraphWidget(QWidget):
    """
    실시간 압축/해제 속도 그래프
    - pyqtgraph: 고성능 OpenGL 그래프
    - fallback: QPainter 기반 그래프
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(180)
        self._speeds: deque = deque(maxlen=MAX_POINTS)
        self._times:  deque = deque(maxlen=MAX_POINTS)
        self._peak_speed  = 0.0
        self._cur_speed   = 0.0

        if HAS_PYQTGRAPH:
            self._init_pyqtgraph()
        else:
            self._init_painter()

        # 통계 라벨
        self._build_stats_row()

        self._update_timer = QTimer()
        self._update_timer.setInterval(500)
        self._update_timer.timeout.connect(self._refresh)

    def _init_pyqtgraph(self):
        pg.setConfigOption('background', '#0d1117')
        pg.setConfigOption('foreground', '#58a6ff')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        self._plot_widget = pg.PlotWidget()
        self._plot_widget.setYRange(0, 10)
        self._plot_widget.showGrid(x=False, y=True, alpha=0.15)
        self._plot_widget.getAxis('left').setLabel('MB/s', color='#8b949e')
        self._plot_widget.getAxis('bottom').setLabel('시간', color='#8b949e')
        self._plot_widget.setMinimumHeight(140)

        # 그래프 라인
        pen  = pg.mkPen(color='#58a6ff', width=2)
        fill = pg.mkBrush(color=(88, 166, 255, 40))
        self._curve = self._plot_widget.plot(
            pen=pen, fillLevel=0, brush=fill
        )
        layout.addWidget(self._plot_widget)

    def _init_painter(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self._canvas = _SpeedCanvas(self)
        layout.addWidget(self._canvas)

    def _build_stats_row(self):
        layout = self.layout()
        if not layout:
            layout = QVBoxLayout(self)
        row = QHBoxLayout()
        row.setContentsMargins(8, 0, 8, 0)

        self._cur_label  = QLabel("현재: -- MB/s")
        self._peak_label = QLabel("최대: -- MB/s")
        self._avg_label  = QLabel("평균: -- MB/s")

        for lbl in (self._cur_label, self._peak_label, self._avg_label):
            lbl.setStyleSheet("color: #8b949e; font-size: 11px;")
            row.addWidget(lbl)
            row.addStretch()

        layout.addLayout(row)

    def add_speed(self, speed_mbps: float):
        """속도 데이터 추가 (외부에서 호출)"""
        self._cur_speed = speed_mbps
        self._speeds.append(speed_mbps)
        self._times.append(time.monotonic())
        if speed_mbps > self._peak_speed:
            self._peak_speed = speed_mbps

    def start(self):
        self._update_timer.start()

    def stop(self):
        self._update_timer.stop()

    def reset(self):
        self._speeds.clear()
        self._times.clear()
        self._peak_speed = 0.0
        self._cur_speed  = 0.0
        self._refresh()

    def _refresh(self):
        speeds = list(self._speeds)
        if not speeds:
            return

        avg = sum(speeds) / len(speeds)

        self._cur_label.setText(f"현재: {self._cur_speed:.1f} MB/s")
        self._peak_label.setText(f"최대: {self._peak_speed:.1f} MB/s")
        self._avg_label.setText(f"평균: {avg:.1f} MB/s")

        if HAS_PYQTGRAPH:
            x = list(range(len(speeds)))
            self._curve.setData(x, speeds)
            if self._peak_speed > 0:
                self._plot_widget.setYRange(0, max(self._peak_speed * 1.2, 1))
        else:
            self._canvas.set_data(speeds)
            self._canvas.update()


class _SpeedCanvas(QWidget):
    """QPainter 기반 속도 그래프 (pyqtgraph 없을 때)"""

    BG_COLOR    = QColor("#0d1117")
    LINE_COLOR  = QColor("#58a6ff")
    FILL_COLOR  = QColor(88, 166, 255, 30)
    GRID_COLOR  = QColor("#21262d")
    TEXT_COLOR  = QColor("#8b949e")

    def __init__(self, parent=None):
        super().__init__(parent)
        self._data: list = []
        self.setMinimumHeight(140)
        self.setStyleSheet("background: #0d1117; border-radius: 6px;")

    def set_data(self, data: list):
        self._data = data

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        pad  = 30

        # 배경
        painter.fillRect(0, 0, w, h, self.BG_COLOR)

        if not self._data:
            painter.setPen(QPen(self.TEXT_COLOR))
            painter.drawText(w // 2 - 60, h // 2, "데이터 없음")
            return

        max_v = max(self._data) if max(self._data) > 0 else 1.0
        n     = len(self._data)
        step  = (w - pad) / max(n - 1, 1)

        # 격자
        painter.setPen(QPen(self.GRID_COLOR, 1))
        for i in range(1, 5):
            y = pad + (h - 2*pad) * i / 4
            painter.drawLine(pad, int(y), w - 10, int(y))

        # 채우기 폴리곤
        points = []
        for i, v in enumerate(self._data):
            x = pad + i * step
            y = h - pad - (v / max_v) * (h - 2*pad)
            points.append(QPoint(int(x), int(y)))

        if len(points) >= 2:
            poly = points + [
                QPoint(int(pad + (n-1) * step), h - pad),
                QPoint(int(pad), h - pad),
            ]
            polygon = QPolygon([p for p in poly])
            painter.setBrush(QBrush(self.FILL_COLOR))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawPolygon(polygon)

            # 라인
            pen = QPen(self.LINE_COLOR, 2)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            for i in range(len(points) - 1):
                painter.drawLine(points[i], points[i+1])

        # Y축 레이블
        painter.setPen(QPen(self.TEXT_COLOR))
        font = QFont()
        font.setPointSize(8)
        painter.setFont(font)
        painter.drawText(2, pad + 4, f"{max_v:.0f}")
        painter.drawText(2, h - pad, "0")

        painter.end()
