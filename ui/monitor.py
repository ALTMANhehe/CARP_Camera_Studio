"""'What Others See' live monitor window.

A tiny optional always-on-top preview that shows the EXACT frame the virtual
camera is sending out (including the CARP loop video when Preview is ON), so
you can never forget you're broadcasting the carp MP4 instead of yourself.
"""

import cv2
import numpy as np

from PyQt6.QtCore import Qt, QTimer, QPoint
from PyQt6.QtGui import QPixmap, QImage, QFont, QPainter, QPen, QBrush, QColor
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton


class CARPMonitor(QWidget):
    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.setWindowTitle("CARP — What Others See")
        self.setWindowFlags(Qt.WindowType.Window |
                           Qt.WindowType.FramelessWindowHint |
                           Qt.WindowType.WindowStaysOnTopHint |
                           Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setMinimumSize(280, 160)
        self.resize(480, 270)
        self._dragging = False
        self._drag_offset = QPoint()

        self.setStyleSheet("""
            QWidget#carpMonitorRoot {
                background-color: rgba(18, 18, 22, 235);
                border: 1px solid #666672;
                border-radius: 10px;
            }
            QLabel#monitorTitle { color: #e8e8e8; font-weight: bold; font-size: 12px; }
            QLabel#monitorHint  { color: #909098; font-size: 10px; }
        """)

        root = QWidget(self)
        root.setObjectName("carpMonitorRoot")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(root)

        lay = QVBoxLayout(root)
        lay.setContentsMargins(8, 6, 8, 7)
        lay.setSpacing(5)

        # Header
        header = QWidget()
        header.setCursor(Qt.CursorShape.OpenHandCursor)
        header.mousePressEvent = lambda e: self._start_drag(e)
        header.mouseMoveEvent = lambda e: self._do_drag(e)
        header.mouseReleaseEvent = lambda e: self._end_drag(e)
        hlay = QHBoxLayout(header)
        hlay.setContentsMargins(2, 0, 0, 0)
        hlay.setSpacing(4)

        title = QLabel("WHAT OTHERS SEE")
        title.setObjectName("monitorTitle")
        hlay.addWidget(title)
        hlay.addStretch(1)

        self._badge = QLabel("SHOWING YOUR CAMERA")
        self._badge.setStyleSheet("color: #7dd3fc; font-weight: bold; font-size: 10px;")
        hlay.addWidget(self._badge)

        close = QPushButton("×")
        close.setFixedWidth(22)
        close.setFixedHeight(22)
        close.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        close.clicked.connect(lambda _c=False: self.hide())
        hlay.addWidget(close)
        lay.addWidget(header)

        # Video area
        self._label = QLabel("Start the camera to see what others see.")
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._label.setStyleSheet("color: #a0a0a8; font-size: 12px;")
        self._label.setMinimumSize(200, 110)
        lay.addWidget(self._label, 1)

        self._fps_label = QLabel("FPS: --")
        self._fps_label.setObjectName("monitorHint")
        self._fps_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        lay.addWidget(self._fps_label)

        # Stats
        self._frames_seen = 0
        self._last_fps_tick = 0.0
        self._last_frame_counter = -1
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _start_drag(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._drag_offset = e.globalPosition().toPoint() - self.frameGeometry().topLeft()
            e.accept()

    def _do_drag(self, e):
        if self._dragging:
            self.move(e.globalPosition().toPoint() - self._drag_offset)
            e.accept()

    def _end_drag(self, e):
        self._dragging = False
        e.accept()

    def _tick(self):
        st = self.win.state
        running = bool(self.win._running and not self.win._stop_pending)
        loop_on = bool(st.get("loop_to_others"))

        if loop_on:
            self._badge.setText("SHOWING CARP VIDEO")
            self._badge.setStyleSheet("color: #fde047; font-weight: bold; font-size: 10px;")
        else:
            self._badge.setText("SHOWING YOUR CAMERA")
            self._badge.setStyleSheet("color: #7dd3fc; font-weight: bold; font-size: 10px;")

        if not running:
            self._label.setText("Camera is off.\nPress Start to see what others see.")
            self._label.setPixmap(QPixmap())
            self._fps_label.setText("FPS: --")
            return

        with st["frame_lock"]:
            frame = st.get("latest_output")
            counter = st.get("frame_counter", 0)

        if frame is None:
            self._label.setText("Waiting for first frame...")
            self._label.setPixmap(QPixmap())
            self._fps_label.setText("FPS: --")
            return

        # FPS tracking based on frame_counter progress
        if counter != self._last_frame_counter:
            self._last_frame_counter = counter
            self._frames_seen += 1
        import time as _t
        now = _t.monotonic()
        if now - self._last_fps_tick >= 1.0:
            fps = self._frames_seen / max(now - self._last_fps_tick, 1e-6)
            self._frames_seen = 0
            self._last_fps_tick = now
            self._fps_label.setText(f"FPS: {fps:5.1f}")

        # Build a BGR copy and overlay badge text (drawn on the copy, not on shared state)
        vis = frame.copy()
        h, w = vis.shape[:2]
        # Scale to label size preserving aspect ratio
        label_size = self._label.size()
        if label_size.width() > 0 and label_size.height() > 0:
            scale = min(label_size.width() / w, label_size.height() / h)
            nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        else:
            nw, nh = w, h
        vis = cv2.resize(vis, (nw, nh), interpolation=cv2.INTER_AREA)

        # Badge text overlay
        text = "CARP VIDEO" if loop_on else "YOUR CAMERA"
        color = (71, 224, 253) if loop_on else (252, 211, 125)  # BGR
        font = cv2.FONT_HERSHEY_SIMPLEX
        (tw, th), _ = cv2.getTextSize(text, font, 0.6, 2)
        x = (nw - tw) // 2
        y = (nh + th) // 2
        cv2.rectangle(vis, (x - 8, y - th - 8), (x + tw + 8, y + 8), (0, 0, 0), -1)
        cv2.putText(vis, text, (x, y), font, 0.6, color, 2, cv2.LINE_AA)

        rgb = cv2.cvtColor(vis, cv2.COLOR_BGR2RGB)
        img = QImage(rgb.data, nw, nh, nw * 3, QImage.Format.Format_RGB888).copy()
        self._label.setPixmap(QPixmap.fromImage(img))
        self._label.setText("")
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)

    def showEvent(self, e):
        super().showEvent(e)
        self._timer.start()
        try:
            self.win._sync_mini_and_tray()
        except Exception:
            pass

    def hideEvent(self, e):
        super().hideEvent(e)
        try:
            self.win._sync_mini_and_tray()
        except Exception:
            pass