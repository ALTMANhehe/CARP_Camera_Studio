"""Mini floating control panel + system tray quick controls.

Lets you toggle CARP effects while Discord (or another app) stays in front.
Handles tiling Wayland compositors (specifically niri, where normal windows
get tiled at full size unless shown as a transient dialog and placed in the
floating layer via niri IPC).
"""

import glob
import json
import os
import shutil
import subprocess

from PyQt6.QtCore import Qt, QPoint, QRect, QEvent, QTimer
from PyQt6.QtGui import QAction, QColor, QIcon, QPainter, QPen, QBrush
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QMenu, QSystemTrayIcon, QApplication, QSizePolicy,
)

from app.config import HERE

# (effect key used by _toggle_effect / forced_effects, short label on mini strip)
MINI_EFFECTS = [
    ("glitch", "Glitch"),
    ("goku_teleport", "Goku"),
    ("face_pixelate", "Pixelate"),
    ("ascii", "ASCII"),
    ("disappear", "Disappear"),
    ("text_overlay", "Text"),
    ("transform_png", "Overlay"),
    ("face_overlay", "Face Img"),
    ("full_overlay", "Full Img"),
    ("watchdog-Ayelinn(WIP)", "Watchdog"),
]

OPACITY_STEPS = [1.0, 0.85, 0.7, 0.55]
BORDER_PX = 8
MINI_TITLE = "CARP Mini"
MIN_W = 280
MIN_H = 125


def _effect_available(win, key: str) -> bool:
    inst = getattr(win, "loader", None)
    if inst is None:
        return False
    if key in inst.instances:
        return True
    if key == "transform_png" and "add_png" in inst.instances:
        return True
    return False


def _effect_on(win, key: str) -> bool:
    try:
        on = bool(win.forced_effects.manual(key))
        if key == "transform_png":
            on = on or bool(win.forced_effects.manual("add_png"))
        return on
    except Exception:
        return False


def _make_tray_icon() -> QIcon:
    path = os.path.join(HERE, "assets", "carplogo.png")
    if os.path.exists(path):
        icon = QIcon(path)
        if not icon.isNull():
            return icon
    from PyQt6.QtGui import QPixmap, QFont
    pm = QPixmap(64, 64)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setBrush(QBrush(QColor("#18181c")))
    p.setPen(QPen(QColor("#d0d0d0"), 2))
    p.drawRoundedRect(4, 4, 56, 56, 12, 12)
    p.setPen(QColor("#ffffff"))
    f = QFont()
    f.setPointSize(28)
    f.setBold(True)
    p.setFont(f)
    p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, "C")
    p.end()
    return QIcon(pm)


class MiniControlPanel(QWidget):
    """Small, frameless, resizable, floating strip of effect toggle buttons."""

    def __init__(self, win):
        # Dialog with a visible transient parent opens in the floating layer on
        # tiling Wayland compositors such as niri.
        flags = (
            Qt.WindowType.Dialog
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        super().__init__(win, flags)
        self.win = win
        self._drag_last_gpos = None
        self._resize_edges = Qt.Edge(0)
        self._resize_last_gpos = None
        self._niri_move_acc = [0, 0]
        self._cursor_target = None

        # Throttled niri relative position application during manual drags
        self._niri_sync_timer = QTimer(self)
        self._niri_sync_timer.setSingleShot(True)
        self._niri_sync_timer.setInterval(25)
        self._niri_sync_timer.timeout.connect(self._flush_niri_move)

        self._mini_mon_timer = QTimer(self)
        self._mini_mon_timer.setInterval(66)
        self._mini_mon_timer.timeout.connect(self._tick_mini_monitor)
        self._mini_mon_timer.start()

        self.setWindowTitle(MINI_TITLE)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setMinimumSize(MIN_W, MIN_H)
        self.setMouseTracking(True)

        self.setStyleSheet("""
            QWidget#carpMiniRoot {
                background-color: rgba(22, 22, 26, 242);
                border: 1px solid #666672;
                border-radius: 10px;
            }
            QLabel#miniTitle {
                color: #e8e8e8;
                font-weight: bold;
                font-size: 12px;
                background: transparent;
            }
            QLabel#miniHint {
                color: #909098;
                font-size: 10px;
                background: transparent;
            }
            QPushButton {
                background-color: #2b2b33;
                color: #e4e4e8;
                border: 1px solid #4a4a52;
                border-radius: 5px;
                padding: 5px 6px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3a3a45;
                border-color: #666672;
            }
            QPushButton:checked {
                background-color: #2e7d32;
                color: #ffffff;
                border-color: #81c784;
            }
            QPushButton#miniCtl {
                background-color: #1d1d23;
                color: #cfcfd6;
                font-weight: normal;
                padding: 2px 5px;
                font-size: 11px;
            }
            QPushButton#miniCtl:hover {
                background-color: #34343e;
            }
        """)

        root = QWidget(self)
        root.setObjectName("carpMiniRoot")
        root.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._root = root
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(root)
        lay = QVBoxLayout(root)
        lay.setContentsMargins(8, 6, 8, 7)
        lay.setSpacing(5)

        # --- Header / drag handle ---
        header = QWidget()
        header.setObjectName("miniHeader")
        header.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        header.setCursor(Qt.CursorShape.OpenHandCursor)
        self._header_widget = header
        hlay = QHBoxLayout(header)
        hlay.setContentsMargins(2, 0, 0, 0)
        hlay.setSpacing(4)

        title = QLabel("CARP  ⠿")
        title.setObjectName("miniTitle")
        title.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        title.setCursor(Qt.CursorShape.OpenHandCursor)
        self._title_label = title
        hlay.addWidget(title)
        hlay.addStretch(1)

        self.btn_opacity = QPushButton("100%")
        self.btn_opacity.setObjectName("miniCtl")
        self.btn_opacity.setFixedHeight(23)
        self.btn_opacity.setToolTip("Transparency: click to cycle 100% / 85% / 70% / 55%")
        self.btn_opacity.clicked.connect(self._cycle_opacity)

        self.btn_full = QPushButton("Full")
        self.btn_full.setObjectName("miniCtl")
        self.btn_full.setFixedHeight(23)
        self.btn_full.setToolTip("Expand back to the full CARP window")
        self.btn_full.clicked.connect(lambda _c=False: self.win.exit_mini_mode())

        self.btn_close = QPushButton("×")
        self.btn_close.setObjectName("miniCtl")
        self.btn_close.setFixedHeight(23)
        self.btn_close.setFixedWidth(24)
        self.btn_close.setToolTip("Close mini bar (reopens full CARP window)")
        self.btn_close.clicked.connect(lambda _c=False: self.win.exit_mini_mode())

        for b in (self.btn_opacity, self.btn_full, self.btn_close):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setCursor(Qt.CursorShape.ArrowCursor)
            hlay.addWidget(b)
        lay.addWidget(header)

        # --- Effect toggle buttons ---
        grid = QGridLayout()
        grid.setSpacing(4)
        self.effect_buttons = {}
        cols = 5
        for key, label in MINI_EFFECTS:
            if not _effect_available(self.win, key):
                continue
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setMinimumWidth(64)
            btn.setMinimumHeight(30)
            btn.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            btn.setCursor(Qt.CursorShape.ArrowCursor)
            full_label = self.win.TOGGLE_LABELS.get(key, label)
            btn.setToolTip(f"{full_label} — click to toggle")
            btn.clicked.connect(
                lambda _c=False, k=key: (
                    self.win._toggle_effect(k),
                    self.sync_states(),
                    self.win._schedule_niri_refocus(),
                )
            )
            n = len(self.effect_buttons)
            grid.addWidget(btn, n // cols, n % cols)
            self.effect_buttons[key] = btn
        lay.addLayout(grid)

        # --- Bottom controls: camera + preview + release all ---
        # --- Live "What Others See" mini monitor ---
        mon_row = QHBoxLayout()
        mon_row.setContentsMargins(0, 0, 0, 0)
        self._mini_mon_label = QLabel("What others see")
        self._mini_mon_label.setMinimumHeight(80)
        self._mini_mon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._mini_mon_label.setStyleSheet(
            "background-color: #0A090A; color: #838283; "
            "border: 1px solid #4a4a55; border-radius: 6px; font-size: 10px;"
        )
        mon_row.addWidget(self._mini_mon_label, 1)
        lay.addLayout(mon_row)

        bot = QHBoxLayout()
        bot.setSpacing(5)
        self.btn_cam = QPushButton("Cam: OFF")
        self.btn_cam.setCheckable(True)
        self.btn_cam.setToolTip("Start / stop the camera")
        self.btn_cam.clicked.connect(self._toggle_camera)
        self.btn_cam.setMinimumHeight(28)
        self.btn_cam.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_cam.setCursor(Qt.CursorShape.ArrowCursor)

        self.btn_preview = QPushButton("Preview: OFF")
        self.btn_preview.setCheckable(True)
        self.btn_preview.setToolTip(
            "CARP preview video (Preview1.mp4) sent to others. "
            "ON: others see CARP video, you see yourself. OFF: others see your camera."
        )
        self.btn_preview.clicked.connect(self._toggle_loop_to_others)
        self.btn_preview.setMinimumHeight(28)
        self.btn_preview.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_preview.setCursor(Qt.CursorShape.ArrowCursor)

        self.btn_release = QPushButton("All Off")
        self.btn_release.setToolTip("Turn off all effects and release gesture toggles")
        self.btn_release.clicked.connect(
            lambda _c=False: (
                self.win._release_all_effects(),
                self.sync_states(),
                self.win._schedule_niri_refocus(),
            )
        )
        self.btn_release.setMinimumHeight(28)
        self.btn_release.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_release.setCursor(Qt.CursorShape.ArrowCursor)

        bot.addWidget(self.btn_cam, 2)
        bot.addWidget(self.btn_preview, 2)
        self.btn_monitor = QPushButton("Monitor: ON")
        self.btn_monitor.setCheckable(True)
        self.btn_monitor.setToolTip("Always-on-top 'What Others See' preview (exact virtual camera output).")
        self.btn_monitor.setMinimumHeight(28)
        self.btn_monitor.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_monitor.setCursor(Qt.CursorShape.ArrowCursor)
        self.btn_monitor.clicked.connect(self._toggle_monitor)
        bot.addWidget(self.btn_monitor, 2)
        bot.addWidget(self.btn_release, 1)
        lay.addLayout(bot)

        # Small hint row (also acts as a drag handle)
        hint_row = QHBoxLayout()
        hint_row.setContentsMargins(0, 0, 0, 0)
        self._hint_label = QLabel("drag header to move · drag edges to resize")
        self._hint_label.setObjectName("miniHint")
        self._hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._hint_label.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._hint_label.setCursor(Qt.CursorShape.OpenHandCursor)
        hint_row.addWidget(self._hint_label, 1)
        grip = QLabel("◢")
        grip.setObjectName("miniHint")
        grip.setFixedWidth(14)
        grip.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom)
        grip.setToolTip("Drag corner to resize")
        self._grip_label = grip
        hint_row.addWidget(grip, 0)
        lay.addLayout(hint_row)

        self.adjustSize()
        self.resize(max(MIN_W, self.width()), max(MIN_H, self.height()))

        # Install one filter on all children so edge/corner resize works even
        # over buttons and labels.
        self.installEventFilter(self)
        for child in self.findChildren(QWidget):
            child.setMouseTracking(True)
            child.installEventFilter(self)

        # Opacity from settings
        try:
            op = float(self.win.settings.get("mini_opacity", 1.0))
        except (TypeError, ValueError):
            op = 1.0
        if op < 0.3 or op > 1.0:
            op = 1.0
        self._opacity = op
        self.setWindowOpacity(op)
        self.btn_opacity.setText(f"{int(round(op * 100))}%")
        self.sync_states()

    # ------------------------------------------------------- border resize
    def _edges_at(self, pt: QPoint):
        edges = Qt.Edge(0)
        w, h = self.width(), self.height()
        if pt.x() < BORDER_PX:
            edges |= Qt.Edge.LeftEdge
        elif pt.x() >= w - BORDER_PX:
            edges |= Qt.Edge.RightEdge
        if pt.y() < BORDER_PX:
            edges |= Qt.Edge.TopEdge
        elif pt.y() >= h - BORDER_PX:
            edges |= Qt.Edge.BottomEdge
        return edges

    @staticmethod
    def _cursor_for_edges(edges):
        has_l = bool(edges & Qt.Edge.LeftEdge)
        has_r = bool(edges & Qt.Edge.RightEdge)
        has_t = bool(edges & Qt.Edge.TopEdge)
        has_b = bool(edges & Qt.Edge.BottomEdge)
        if (has_l and has_t) or (has_r and has_b):
            return Qt.CursorShape.SizeFDiagCursor
        if (has_r and has_t) or (has_l and has_b):
            return Qt.CursorShape.SizeBDiagCursor
        if has_l or has_r:
            return Qt.CursorShape.SizeHorCursor
        if has_t or has_b:
            return Qt.CursorShape.SizeVerCursor
        return None

    def _clear_cursor_override(self):
        w = self._cursor_target
        if w is not None:
            try:
                w.unsetCursor()
            except Exception:
                pass
        self._cursor_target = None

    def _queue_niri_move(self, dx: int, dy: int):
        if dx == 0 and dy == 0:
            return
        self._niri_move_acc[0] += int(dx)
        self._niri_move_acc[1] += int(dy)
        if not self._niri_sync_timer.isActive():
            self._niri_sync_timer.start()

    def _flush_niri_move(self):
        dx, dy = self._niri_move_acc
        self._niri_move_acc = [0, 0]
        if (dx != 0 or dy != 0) and self.win._is_niri and self.win._in_mini_mode:
            self.win._niri_move_by_now(dx, dy)

    def _apply_manual_resize(self, gpos: QPoint):
        if self._resize_last_gpos is None:
            self._resize_last_gpos = gpos
            return
        dx = gpos.x() - self._resize_last_gpos.x()
        dy = gpos.y() - self._resize_last_gpos.y()
        self._resize_last_gpos = gpos

        e = self._resize_edges
        min_w, min_h = self.minimumWidth(), self.minimumHeight()
        w, h = self.width(), self.height()
        new_w, new_h = w, h
        if e & Qt.Edge.LeftEdge:
            new_w = max(min_w, min(1600, w - dx))
        elif e & Qt.Edge.RightEdge:
            new_w = max(min_w, min(1600, w + dx))
        if e & Qt.Edge.TopEdge:
            new_h = max(min_h, min(1000, h - dy))
        elif e & Qt.Edge.BottomEdge:
            new_h = max(min_h, min(1000, h + dy))

        # Actual size change applied (accounts for minimum-size clamping)
        actual_dw = new_w - w
        actual_dh = new_h - h
        pos_dx = -actual_dw if (e & Qt.Edge.LeftEdge) else 0
        pos_dy = -actual_dh if (e & Qt.Edge.TopEdge) else 0

        if self.win._is_niri:
            self.resize(new_w, new_h)
            self.win._niri_resize_now(new_w, new_h, actual_dw, actual_dh)
            self._queue_niri_move(pos_dx, pos_dy)
        else:
            self.setGeometry(self.x() + pos_dx, self.y() + pos_dy, new_w, new_h)

    # ------------------------------------------------------- event filter
    def eventFilter(self, obj, event):
        try:
            return self._handle_event(obj, event)
        except Exception:
            return False

    def _handle_event(self, obj, event):
        et = event.type()

        # 1) Manual resize in progress (fallback when compositor didn't take it)
        if self._resize_edges != Qt.Edge(0):
            if et == QEvent.Type.MouseMove:
                if event.buttons() & Qt.MouseButton.LeftButton:
                    self._apply_manual_resize(event.globalPosition().toPoint())
                    return True
            elif et == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
                self._apply_manual_resize(event.globalPosition().toPoint())
                self._resize_edges = Qt.Edge(0)
                self._resize_last_gpos = None
                self._niri_sync_timer.stop()
                self._flush_niri_move()
                self._clear_cursor_override()
                self._save_size_and_pos()
                return True

        # 2) Track edge hover for resize cursor + border press to start resize
        if et in (QEvent.Type.MouseMove, QEvent.Type.MouseButtonPress):
            if hasattr(event, "globalPosition"):
                gpos = event.globalPosition().toPoint()
            else:
                gpos = QPoint(event.globalX(), event.globalY())
            lpos = self.mapFromGlobal(gpos)
            in_outer = self.rect().adjusted(-BORDER_PX, -BORDER_PX, BORDER_PX, BORDER_PX).contains(lpos)
            edges = self._edges_at(lpos) if in_outer else Qt.Edge(0)

            if edges:
                self._clear_cursor_override()
                shape = self._cursor_for_edges(edges)
                if shape is not None and isinstance(obj, QWidget):
                    obj.setCursor(shape)
                    self._cursor_target = obj
            elif self._cursor_target is not None and et == QEvent.Type.MouseMove:
                self._clear_cursor_override()

            if et == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton and edges:
                self._clear_cursor_override()
                handle = self.windowHandle()
                started = False
                if handle is not None and hasattr(handle, "startSystemResize"):
                    started = bool(handle.startSystemResize(edges))
                if started:
                    # Compositor owns the interactive resize from here.
                    QTimer.singleShot(1500, self._poll_niri_external_resize)
                    return True
                # Fallback manual resize
                self._resize_edges = edges
                self._resize_last_gpos = gpos
                return True

        # 3) Leave: restore cursor
        if et == QEvent.Type.Leave and obj is self._cursor_target:
            self._clear_cursor_override()

        # 4) Drag to move via header / title / hint label
        if obj in (self._header_widget, self._title_label, self._hint_label):
            if et == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                handle = self.windowHandle()
                started = False
                if handle is not None and hasattr(handle, "startSystemMove"):
                    started = bool(handle.startSystemMove())
                if started:
                    QTimer.singleShot(1500, self._save_size_and_pos)
                    return True
                self._drag_last_gpos = event.globalPosition().toPoint()
                return True
            if et == QEvent.Type.MouseMove and self._drag_last_gpos is not None:
                if event.buttons() & Qt.MouseButton.LeftButton:
                    gpos = event.globalPosition().toPoint()
                    dx = gpos.x() - self._drag_last_gpos.x()
                    dy = gpos.y() - self._drag_last_gpos.y()
                    self._drag_last_gpos = gpos
                    if self.win._is_niri:
                        self._queue_niri_move(dx, dy)
                    else:
                        self.move(self.x() + dx, self.y() + dy)
                    return True
            if et == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
                if self._drag_last_gpos is not None:
                    self._drag_last_gpos = None
                    self._niri_sync_timer.stop()
                    self._flush_niri_move()
                    QTimer.singleShot(120, self._save_size_and_pos)
                    self._save_size_and_pos()

        # 5) Schedule refocus after any click inside mini bar on niri
        if et == QEvent.Type.MouseButtonRelease and self.win._is_niri and self.win._in_mini_mode:
            self.win._schedule_niri_refocus(80)

        return False

    def _poll_niri_external_resize(self):
        # Once compositor-driven resize finishes (focus returns / timer fires), persist size.
        if self.isVisible() and self._resize_edges == Qt.Edge(0):
            self._save_size_and_pos()

    def _save_size_and_pos(self):
        try:
            if self.win._is_niri:
                info = self.win._niri_mini_info()
                if info is not None:
                    pos = info["layout"].get("tile_pos_in_workspace_view")
                    sz = info["layout"].get("window_size")
                    if pos:
                        self.win.settings["mini_pos"] = [int(pos[0]), int(pos[1])]
                    if sz:
                        self.win.settings["mini_size"] = [int(sz[0]), int(sz[1])]
                    self.win._save_settings()
                    return
            self.win.settings["mini_pos"] = [self.x(), self.y()]
            self.win.settings["mini_size"] = [self.width(), self.height()]
            self.win._save_settings()
        except Exception:
            pass

    def _save_pos(self):
        self._save_size_and_pos()

    def _cycle_opacity(self):
        try:
            cur_idx = min(range(len(OPACITY_STEPS)),
                          key=lambda i: abs(OPACITY_STEPS[i] - self._opacity))
            nxt = OPACITY_STEPS[(cur_idx + 1) % len(OPACITY_STEPS)]
        except Exception:
            nxt = 1.0
        self._opacity = nxt
        self.setWindowOpacity(nxt)
        self.btn_opacity.setText(f"{int(round(nxt * 100))}%")
        try:
            self.win.settings["mini_opacity"] = nxt
            self.win._save_settings()
        except Exception:
            pass
        self.win._schedule_niri_refocus()

    def _toggle_camera(self):
        if self.win._running and not self.win._stop_pending:
            self.win._stop()
        else:
            self.win._start()
        self.sync_states()
        self.win._schedule_niri_refocus()

    def _tick_mini_monitor(self):
        import cv2
        from PyQt6.QtGui import QPixmap, QImage
        st = self.win.state
        running = bool(self.win._running and not self.win._stop_pending)
        if not running:
            self._mini_mon_label.setText("Camera off")
            self._mini_mon_label.setPixmap(QPixmap())
            return
        loop_on = bool(st.get("loop_to_others"))
        with st["frame_lock"]:
            frame = st.get("latest_output")
        if frame is None:
            return
        if loop_on:
            from ui.loop_feed import LOOP_VIDEO
            frame = LOOP_VIDEO.frame(frame.shape[1], frame.shape[0])
        vis = frame.copy()
        avail = self._mini_mon_label.size()
        h, w = vis.shape[:2]
        if avail.width() > 0 and avail.height() > 0:
            scale = min(avail.width() / w, avail.height() / h)
            nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        else:
            nw, nh = w, h
        vis = cv2.resize(vis, (nw, nh), interpolation=cv2.INTER_AREA)
        rgb = cv2.cvtColor(vis, cv2.COLOR_BGR2RGB)
        img = QImage(rgb.data, nw, nh, nw * 3, QImage.Format.Format_RGB888).copy()
        self._mini_mon_label.setPixmap(QPixmap.fromImage(img))
        self._mini_mon_label.setText("")

    def _toggle_monitor(self, *_):
        if self.win.monitor_window is None:
            from ui.monitor import CARPMonitor
            self.win.monitor_window = CARPMonitor(self.win)
        self.win.monitor_window.setVisible(not self.win.monitor_window.isVisible())

    def _toggle_loop_to_others(self, *_):
        self.win._toggle_loop_to_others()
        self.sync_states()
        self.win._schedule_niri_refocus()

    def sync_states(self):
        for key, btn in self.effect_buttons.items():
            on = _effect_on(self.win, key)
            if btn.isChecked() != on:
                btn.setChecked(on)
        cam_on = bool(self.win._running and not self.win._stop_pending)
        cam_text = "Cam: ON" if cam_on else "Cam: OFF"
        if self.btn_cam.text() != cam_text:
            self.btn_cam.setText(cam_text)
        if self.btn_cam.isChecked() != cam_on:
            self.btn_cam.setChecked(cam_on)
        prev_on = bool(self.win.state.get("loop_to_others"))
        prev_text = f"Preview: {'ON' if prev_on else 'OFF'}"
        if self.btn_preview.text() != prev_text:
            self.btn_preview.setText(prev_text)
        if self.btn_preview.isChecked() != prev_on:
            self.btn_preview.setChecked(prev_on)
        mon_on = True
        mon_text = "Monitor: ON"
        if self.btn_monitor.text() != mon_text:
            self.btn_monitor.setText(mon_text)
        if not self.btn_monitor.isChecked():
            self.btn_monitor.setChecked(True)

    def closeEvent(self, event):
        if getattr(self.win, "_quitting", False):
            event.accept()
            return
        event.ignore()
        self.win.exit_mini_mode()


class MiniTrayMixin:
    """Methods mixed into CarpQt to manage mini mode and the system tray."""

    def _init_mini_tray(self):
        self._mini_panel = None
        self._in_mini_mode = False
        self._quitting = False
        self._tray_icon = None
        self._tray_menu = None
        self._tray_available = False
        self._tray_notified = False
        self._tray_effect_actions = {}
        self._pre_mini_geometry = None
        self._external_focus_id = None
        self._external_focus_ws = None
        self._niri_win_id = None
        self._niri_cache_ts = 0.0

        # Detect niri (scrollable-tiling Wayland compositor)
        self._niri_bin = shutil.which("niri")
        self._is_niri = bool(self._niri_bin) and (
            bool(os.environ.get("NIRI_SOCKET"))
            or os.environ.get("XDG_CURRENT_DESKTOP", "").lower() == "niri"
            or os.environ.get("DESKTOP_SESSION", "").lower() == "niri"
        )
        self._niri_env = dict(os.environ)
        if self._is_niri and not self._niri_env.get("NIRI_SOCKET"):
            uid = os.getuid() if hasattr(os, "getuid") else 1000
            socks = sorted(glob.glob(f"/run/user/{uid}/niri.*.sock"))
            if socks:
                self._niri_env["NIRI_SOCKET"] = socks[0]

        self._niri_focus_timer = QTimer(self)
        self._niri_focus_timer.setInterval(600)
        self._niri_focus_timer.timeout.connect(self._track_niri_focus)

        app = QApplication.instance()
        if app is not None:
            app.setQuitOnLastWindowClosed(False)
            try:
                app.aboutToQuit.connect(self._cleanup_for_quit)
            except Exception:
                pass

        if QSystemTrayIcon.isSystemTrayAvailable():
            try:
                self._setup_tray()
            except Exception as exc:
                self._tray_available = False
                self._log(f"System tray unavailable: {exc}")

    # ------------------------------------------------------------------ tray
    def _setup_tray(self):
        self._tray_icon = QSystemTrayIcon(self)
        self._tray_icon.setIcon(_make_tray_icon())
        self._tray_icon.setToolTip("CARP — Carp Camera Studio")

        menu = QMenu()
        self._tray_menu = menu
        self._tray_menu.setStyleSheet("""
            QMenu { background-color: #1c1c22; color: #e6e6ea; border: 1px solid #44444c; }
            QMenu::item:selected { background-color: #34343e; }
            QMenu::item:checked { color: #81c784; }
        """)

        a_open = QAction("Open CARP Window", menu)
        a_open.triggered.connect(lambda _c=False: self._show_full_window())
        menu.addAction(a_open)
        self._tray_open_action = a_open

        a_mini = QAction("Mini Mode (Floating Bar)", menu)
        a_mini.triggered.connect(lambda _c=False: self.toggle_mini_mode())
        menu.addAction(a_mini)

        menu.addSeparator()

        self._tray_cam_action = QAction("Start Camera", menu)
        self._tray_cam_action.triggered.connect(
            lambda _c=False: (self._start() if not self._running else self._stop()))
        menu.addAction(self._tray_cam_action)

        self._tray_preview_action = QAction("Preview (CARP Video): OFF", menu)
        self._tray_preview_action.setCheckable(True)
        self._tray_preview_action.setToolTip(
            "ON: others see the CARP preview video; OFF: others see your camera"
        )
        self._tray_preview_action.triggered.connect(
            lambda _c=False: self._toggle_loop_to_others())
        menu.addAction(self._tray_preview_action)

        self._tray_monitor_action = QAction("Monitor: OFF", menu)
        self._tray_monitor_action.setCheckable(True)
        self._tray_monitor_action.setToolTip(
            "Always-on-top 'What Others See' preview (exact virtual camera output)."
        )
        self._tray_monitor_action.triggered.connect(
            lambda _c=False: self._toggle_monitor())
        menu.addAction(self._tray_monitor_action)

        menu.addSeparator()

        seen_labels = set()
        mini_keys = [x[0] for x in MINI_EFFECTS]
        preferred_order = mini_keys + [k for k in self.TOGGLE_LABELS.keys() if k not in mini_keys]
        for key in preferred_order:
            if key not in self.TOGGLE_LABELS:
                continue
            if not _effect_available(self, key):
                continue
            label = self.TOGGLE_LABELS[key]
            if label in seen_labels:
                continue
            seen_labels.add(label)
            act = QAction(label, menu)
            act.setCheckable(True)
            act.triggered.connect(
                lambda _c=False, k=key: (self._toggle_effect(k), self._sync_mini_and_tray()))
            menu.addAction(act)
            self._tray_effect_actions[key] = act

        menu.addSeparator()

        a_rel = QAction("Release All Effects", menu)
        a_rel.triggered.connect(lambda _c=False: self._release_all_effects())
        menu.addAction(a_rel)

        menu.addSeparator()

        a_quit = QAction("Quit CARP", menu)
        a_quit.triggered.connect(lambda _c=False: self.quit_app())
        menu.addAction(a_quit)

        self._tray_icon.setContextMenu(menu)
        self._tray_icon.activated.connect(self._on_tray_activated)
        self._tray_icon.show()
        self._tray_available = True
        self._sync_mini_and_tray()

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Context:
            return
        if self._in_mini_mode:
            self._show_full_window()
        elif not self.isVisible():
            self._show_full_window()
        else:
            self.hide()

    # ------------------------------------------------------------- niri IPC
    def _niri_json(self, *args):
        try:
            r = subprocess.run(
                [self._niri_bin, "msg", "--json", *args],
                capture_output=True, text=True, timeout=1.5, env=self._niri_env,
            )
            if r.returncode == 0:
                return json.loads(r.stdout or "null")
        except Exception:
            pass
        return None

    def _niri_action_now(self, *args):
        try:
            subprocess.run(
                [self._niri_bin, "msg", "action", *args],
                capture_output=True, text=True, timeout=1.5, env=self._niri_env,
            )
        except Exception:
            pass

    def _niri_mini_info(self):
        wins = self._niri_json("windows") or []
        for w in wins:
            if w.get("pid") == os.getpid() and w.get("title") == MINI_TITLE:
                self._niri_win_id = w.get("id")
                return w
        self._niri_win_id = None
        return None

    def _niri_mini_id(self):
        # Reuse cached window id while mini panel is alive and visible.
        if self._niri_win_id is not None and self._mini_panel is not None and self._mini_panel.isVisible():
            return self._niri_win_id
        info = self._niri_mini_info()
        return info.get("id") if info else None

    def _niri_move_by_now(self, dx: int, dy: int):
        wid = self._niri_mini_id()
        if wid is None:
            return
        self._niri_action_now(
            "move-floating-window", "--id", str(wid),
            "-x", f"{int(dx):+d}", "-y", f"{int(dy):+d}",
        )

    def _niri_resize_now(self, w: int, h: int, dw: int, dh: int):
        wid = self._niri_mini_id()
        if wid is None:
            return
        if dw != 0:
            self._niri_action_now("set-window-width", "--id", str(wid), f"{int(dw):+d}")
        if dh != 0:
            self._niri_action_now("set-window-height", "--id", str(wid), f"{int(dh):+d}")

    def _schedule_niri_refocus(self, delay_ms: int = 90):
        if not getattr(self, "_is_niri", False) or not self._in_mini_mode:
            return
        QTimer.singleShot(delay_ms, self._refocus_external_window)

    def _track_niri_focus(self):
        if not self._is_niri or not self._in_mini_mode:
            return
        d = self._niri_json("focused-window")
        if not isinstance(d, dict) or not d:
            return
        wid = d.get("id")
        if wid is None:
            return
        # Ignore CARP's own windows
        if d.get("pid") == os.getpid() or d.get("title") in (MINI_TITLE, self.windowTitle()):
            return
        self._external_focus_id = wid
        self._external_focus_ws = d.get("workspace_id")

    def _refocus_external_window(self):
        if not self._is_niri or not self._in_mini_mode or self._quitting:
            return
        fid = self._external_focus_id
        if fid is None:
            wins = self._niri_json("windows") or []
            candidates = [w for w in wins if w.get("pid") != os.getpid() and w.get("title") != MINI_TITLE]
            candidates.sort(
                key=lambda w: (w.get("focus_timestamp") or {}).get("secs", 0)
                + (w.get("focus_timestamp") or {}).get("nanos", 0) / 1e9,
                reverse=True,
            )
            if candidates:
                fid = candidates[0].get("id")
                self._external_focus_id = fid
        if fid is not None:
            self._niri_action_now("focus-window", "--id", str(fid))
            # Keep mini bar stacked above other floating windows (raise_ doesn't change focus).
            QTimer.singleShot(120, self._raise_mini_if_active)

    def _raise_mini_if_active(self):
        if self._in_mini_mode and self._mini_panel is not None and self._mini_panel.isVisible():
            self._mini_panel.raise_()

    # ------------------------------------------------------------- mini mode
    def toggle_mini_mode(self):
        if getattr(self, "_in_mini_mode", False):
            self.exit_mini_mode()
        else:
            self.enter_mini_mode()

    def enter_mini_mode(self):
        if self._in_mini_mode:
            if self._mini_panel is not None:
                self._mini_panel.show()
                self._mini_panel.raise_()
            return

        # Remember which external app (e.g. Discord) had focus before CARP.
        if self._is_niri:
            d = self._niri_json("focused-window")
            if isinstance(d, dict) and d and d.get("pid") != os.getpid():
                self._external_focus_id = d.get("id")
                self._external_focus_ws = d.get("workspace_id")
            else:
                self._external_focus_id = None

        self._pre_mini_geometry = self.saveGeometry()
        if self._mini_panel is None:
            self._mini_panel = MiniControlPanel(self)

        # Compute desired size
        size = self.settings.get("mini_size")
        desired_w, desired_h = None, None
        if isinstance(size, list) and len(size) == 2:
            try:
                desired_w = max(MIN_W, min(1400, int(size[0])))
                desired_h = max(MIN_H, min(1000, int(size[1])))
            except Exception:
                desired_w = desired_h = None
        if desired_w is None:
            self._mini_panel.adjustSize()
            desired_w = max(MIN_W, self._mini_panel.width())
            desired_h = max(MIN_H, self._mini_panel.height())
        self._mini_panel.resize(desired_w, desired_h)

        pos = self.settings.get("mini_pos")
        desired_pos = None
        if isinstance(pos, list) and len(pos) == 2:
            try:
                desired_pos = (int(pos[0]), int(pos[1]))
            except Exception:
                desired_pos = None
        if desired_pos is None and not self._is_niri:
            screen = QApplication.primaryScreen()
            if screen is not None:
                avail = screen.availableGeometry()
                desired_pos = (avail.right() - desired_w - 24, avail.top() + 60)

        # IMPORTANT (niri/Wayland): show the dialog BEFORE hiding the main window
        # so Qt sets the Wayland transient parent and niri opens it floating at
        # the requested size instead of tiling it fullscreen.
        self._mini_panel.show()
        self._mini_panel.raise_()
        self._in_mini_mode = True
        self.hide()

        if self._is_niri:
            # Ensure floating and exact size via niri IPC (never focuses it).
            self._niri_place_mini_after_show(desired_w, desired_h, desired_pos)
            # If Discord is on a different workspace than this mini window, bring
            # the mini bar to Discord's workspace without switching focus yet.
            self._move_mini_to_external_workspace()
            self._niri_focus_timer.start()
            self._schedule_niri_refocus(120)
            self._schedule_niri_refocus(380)
            self._schedule_niri_refocus(800)
            self._log("Mini mode ON (floating bar). Drag edges to resize, header to move. Click 'Full' to expand.")
        else:
            if desired_pos is not None:
                self._mini_panel.move(*desired_pos)
            self._mini_panel.raise_()
            self._log("Mini mode ON: floating bar stays on top of other windows. Drag edges to resize.")

        self._mini_panel.sync_states()
        self._sync_mini_and_tray()

    def _niri_place_mini_after_show(self, w, h, pos):
        info = self._niri_mini_info()
        if info is None:
            # Give compositor a moment to map the surface, then retry once.
            QTimer.singleShot(200, lambda: self._niri_place_mini_retry(w, h, pos))
            return
        wid = info["id"]
        if not info.get("is_floating"):
            self._niri_action_now("move-window-to-floating", "--id", str(wid))
        self._niri_action_now("set-window-width", "--id", str(wid), str(int(w)))
        self._niri_action_now("set-window-height", "--id", str(wid), str(int(h)))
        if pos is not None:
            self._niri_action_now("move-floating-window", "--id", str(wid), "-x", str(int(pos[0])), "-y", str(int(pos[1])))

    def _niri_place_mini_retry(self, w, h, pos):
        if not self._in_mini_mode:
            return
        info = self._niri_mini_info()
        if info is None:
            return
        wid = info["id"]
        if not info.get("is_floating"):
            self._niri_action_now("move-window-to-floating", "--id", str(wid))
        self._niri_action_now("set-window-width", "--id", str(wid), str(int(w)))
        self._niri_action_now("set-window-height", "--id", str(wid), str(int(h)))

    def _move_mini_to_external_workspace(self):
        info = self._niri_mini_info()
        target_ws = self._external_focus_ws
        if info is None or target_ws is None:
            return
        if info.get("workspace_id") == target_ws:
            return
        workspaces = self._niri_json("workspaces") or []
        ref = None
        for ws in workspaces:
            if ws.get("id") == target_ws:
                ref = ws.get("name") or str(ws.get("idx"))
                break
        if ref is not None:
            # --focus false keeps focus on the original workspace / current app
            self._niri_action_now(
                "move-window-to-workspace",
                "--window-id", str(info["id"]),
                "--focus", "false",
                str(ref),
            )

    def exit_mini_mode(self):
        if hasattr(self, "_niri_focus_timer"):
            self._niri_focus_timer.stop()
        if self._mini_panel is not None:
            if self._mini_panel.isVisible():
                self._mini_panel._save_size_and_pos()
            self._mini_panel.hide()
        self._in_mini_mode = False
        self._niri_win_id = None
        if self._pre_mini_geometry is not None:
            self.restoreGeometry(self._pre_mini_geometry)
        self.showNormal()
        self.raise_()
        self.activateWindow()
        self._sync_mini_and_tray()

    def _show_full_window(self):
        if self._in_mini_mode:
            self.exit_mini_mode()
        else:
            self.showNormal()
            self.raise_()
            self.activateWindow()

    # ------------------------------------------------------------- quitting
    def quit_app(self):
        self._quitting = True
        self._cleanup_for_quit()
        app = QApplication.instance()
        if app is not None:
            app.quit()
        else:
            self.close()

    def _cleanup_for_quit(self):
        if getattr(self, "_cleanup_done", False):
            return
        self._cleanup_done = True
        self._quitting = True
        try:
            if hasattr(self, "_niri_focus_timer"):
                self._niri_focus_timer.stop()
        except Exception:
            pass
        try:
            from ui.sound_player import _stop_all_sounds
            _stop_all_sounds()
        except Exception:
            pass
        try:
            if self._running and self.state.get("stop_event") is not None:
                self.state["stop_event"].set()
                self._stop_pending = False
        except Exception:
            pass
        try:
            if getattr(self, "worker_thread", None) is not None:
                self.worker_thread.quit()
                self.worker_thread.wait(3000)
        except Exception:
            pass
        try:
            if self._mini_panel is not None:
                self._mini_panel.close()
        except Exception:
            pass
        try:
            if self._tray_icon is not None:
                self._tray_icon.hide()
        except Exception:
            pass

    def closeEvent(self, event):
        if getattr(self, "_quitting", False):
            self._cleanup_for_quit()
            event.accept()
            return
        if getattr(self, "_tray_available", False) and self._tray_icon is not None:
            event.ignore()
            self.hide()
            self._log("Window hidden to system tray — camera keeps running. Use tray icon for effects or Quit.")
            if not getattr(self, "_tray_notified", False):
                self._tray_notified = True
                try:
                    self._tray_icon.showMessage(
                        "CARP is still running",
                        "Camera stays live. Left-click the tray icon to reopen, or right-click for effect toggles.",
                        QSystemTrayIcon.MessageIcon.Information,
                        4000,
                    )
                except Exception:
                    pass
            return
        self._quitting = True
        self._cleanup_for_quit()
        event.accept()
        app = QApplication.instance()
        if app is not None:
            app.setQuitOnLastWindowClosed(True)

    # ------------------------------------------------------------- syncing
    def _sync_mini_and_tray(self):
        mp = getattr(self, "_mini_panel", None)
        if mp is not None and mp.isVisible():
            mp.sync_states()
        tray = getattr(self, "_tray_icon", None)
        if tray is not None and getattr(self, "_tray_available", False):
            cam_live = bool(self._running and not self._stop_pending)
            if hasattr(self, "_tray_cam_action"):
                self._tray_cam_action.setText("Stop Camera" if cam_live else "Start Camera")
            if hasattr(self, "_tray_preview_action"):
                prev_on = bool(self.state.get("loop_to_others"))
                prev_text = f"Preview (CARP Video): {'ON' if prev_on else 'OFF'}"
                if self._tray_preview_action.text() != prev_text:
                    self._tray_preview_action.setText(prev_text)
                if self._tray_preview_action.isChecked() != prev_on:
                    self._tray_preview_action.setChecked(prev_on)
            on_labels = []
            for key, act in self._tray_effect_actions.items():
                on = _effect_on(self, key)
                if act.isChecked() != on:
                    act.setChecked(on)
                if on:
                    on_labels.append(self.TOGGLE_LABELS.get(key, key))
            tip = f"CARP — Cam {'ON' if cam_live else 'OFF'}"
            if on_labels:
                tip += " | ON: " + ", ".join(on_labels[:4])
                if len(on_labels) > 4:
                    tip += f" +{len(on_labels) - 4}"
            if self._tray_icon.toolTip() != tip:
                self._tray_icon.setToolTip(tip)
