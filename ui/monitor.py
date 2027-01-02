"""Persistent "What Others See" overlay on the preview screen.

A small always-visible window pinned to the top-right corner of the live
preview. It shows the EXACT frame the virtual camera is sending out (including
the CARP loop video when Preview is ON) with an FPS counter and a LIVE /
SHOWING CARP VIDEO badge, so you can never forget you're broadcasting the
carp MP4 instead of yourself.
"""

import time as _time

import cv2
import numpy as np

from PyQt6.QtCore import Qt, QPoint, QTimer
from PyQt6.QtGui import QPixmap, QImage
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget


class CARPMonitor(QWidget):
    """Overlay shown on top of the live preview, pinned to its top-right corner."""

    def __init__(self, win):
        super().__init__(win)  # child widget of main window
        self.win = win
        self.setObjectName("carpMonitorOverlay")
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

        # Display size (min 320x180, default 420x240).
        self.setMinimumSize(220, 130)
        self.resize(300, 170)

        self._frames_seen = 0
        self._last_fps_tick = 0.0
        self._last_frame_counter = -1

        self.setStyleSheet("""
            QWidget#carpMonitorOverlay {
                background-color: rgba(18, 18, 22, 235);
                border: 1px solid #4a4a55;
                border-radius: 10px;
            }
            QLabel#monTitle { color: #e8e8e8; font-weight: bold; font-size: 11px; }
            QLabel#monHint  { color: #909098; font-size: 10px; }
        """)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 3, 4, 3)
        lay.setSpacing(2)

        # No header text; just the frame + FPS.

        self._label = QLabel("Waiting for frames...")
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._label.setMinimumHeight(70)
        self._label.setStyleSheet("color: #a0a0a8; font-size: 11px;")
        lay.addWidget(self._label, 1)

        pass

        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _tick(self):
        st = self.win.state
        running = bool(self.win._running and not self.win._stop_pending)
        if not running:
            self._label.setText("Camera is off.")
            self._label.setPixmap(QPixmap())
            return

        loop_on = bool(st.get("loop_to_others"))
        with st["frame_lock"]:
            frame = st.get("latest_output")
            counter = st.get("frame_counter", 0)

        if frame is None:
            self._label.setText("Waiting for first frame...")
            self._label.setPixmap(QPixmap())
            return

        if loop_on:
            from ui.loop_feed import LOOP_VIDEO
            frame = LOOP_VIDEO.frame(frame.shape[1], frame.shape[0])

        if counter != self._last_frame_counter:
            self._last_frame_counter = counter
            self._frames_seen += 1
        now = _time.monotonic()
        if now - self._last_fps_tick >= 1.0:
            fps = self._frames_seen / max(now - self._last_fps_tick, 1e-6)
            self._frames_seen = 0
            self._last_fps_tick = now
            pass

        vis = frame.copy()
        h, w = vis.shape[:2]
        avail = self._label.size()
        if avail.width() > 0 and avail.height() > 0:
            scale = min(avail.width() / w, avail.height() / h)
            nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        else:
            nw, nh = w, h
        vis = cv2.resize(vis, (nw, nh), interpolation=cv2.INTER_AREA)

        rgb = cv2.cvtColor(vis, cv2.COLOR_BGR2RGB)
        img = QImage(rgb.data, nw, nh, nw * 3, QImage.Format.Format_RGB888).copy()
        self._label.setPixmap(QPixmap.fromImage(img))
        self._label.setText("")