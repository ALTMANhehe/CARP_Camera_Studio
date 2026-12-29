"""Idle splash video in the preview, with a wave transition on Start / Stop."""

import os
import time

import cv2
import numpy as np
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QImage, QPixmap

from app.config import HERE
from ui.common import _widget_alive


class SplashPreviewMixin:
    def _init_splash(self):
        self._splash_opacity = self._splash_target = self._splash_anim_from = 1.0
        self._splash_anim_start = 0.0
        self._splash_duration = 3.0
        self._frame_raw = None
        self._stop_pending = False
        self._stop_fade_done_time = 0.0

    def _open_splash_video(self):
        """Pics/ first, then the copy that ships inside ui/."""
        paths = (os.path.join(HERE, "Pics", "Preview1.mp4"),
                 os.path.join(os.path.dirname(os.path.abspath(__file__)), "Preview1.mp4"))
        for path in paths:
            if os.path.exists(path):
                cap = cv2.VideoCapture(path)
                if cap.isOpened():
                    self._log(f"Preview video: {path}")
                    return cap
        self._log("Preview video could not be loaded. Looked at: " + " | ".join(paths))
        return cv2.VideoCapture()  # closed, so it is not retried every tick

    def _splash_frame(self, frame_bgr):
        """A new camera frame arrived (already mirrored if needed)."""
        self._frame_raw = frame_bgr
        if not self._stop_pending:
            self._set_splash_target(0.0)

    def _splash_tick(self):
        animating = self._tick_splash_opacity()
        if animating or self._splash_opacity > 0.0:
            self._composite_preview()
        if self._stop_pending and self._splash_opacity >= 1.0:
            # hold the splash for 0.5s, then really stop the camera
            if not self._stop_fade_done_time:
                self._stop_fade_done_time = time.monotonic()
            elif time.monotonic() - self._stop_fade_done_time >= 0.5:
                self._stop_pending = False
                self.state["stop_event"].set()

    def _splash_reset(self):
        """The camera is off: drop the last frame and go back to the splash."""
        self._stop_pending = False
        self._frame_raw = None
        with self.state["frame_lock"]:
            self.state["latest_preview"] = None
            self.state["latest_output"] = None
        self._last_shown_counter = self.state["frame_counter"]
        self._show_preview_placeholder()

    def _set_splash_target(self, target: float):
        if abs(target - getattr(self, "_splash_target", 1.0)) < 1e-6:
            return
        self._splash_anim_from = getattr(self, "_splash_opacity", 1.0)
        self._splash_target = float(target)
        self._splash_anim_start = time.monotonic()

    def _tick_splash_opacity(self) -> bool:
        opacity = getattr(self, "_splash_opacity", 1.0)
        target = getattr(self, "_splash_target", 1.0)
        if abs(opacity - target) < 1e-6:
            return False
        dur = max(0.01, float(getattr(self, "_splash_duration", 0.45)))
        t = min(1.0, (time.monotonic() - getattr(self, "_splash_anim_start", 0.0)) / dur)
        eased = t * t * (3.0 - 2.0 * t)  # smoothstep
        anim_from = getattr(self, "_splash_anim_from", opacity)
        self._splash_opacity = anim_from + (target - anim_from) * eased
        if t >= 1.0:
            self._splash_opacity = target
        return True

    def _composite_preview(self):
        """Wave-slide transition: rings go horizontal, splash slides left with sine-wave edge.

        When the camera starts, the dashed rings straighten into horizontal speed lines
        while the carp + black background slide off-screen left, revealing the live
        webcam through a wavy trailing edge.
        """
        preview = getattr(self, "preview_label", None)
        if not _widget_alive(preview):
            return
        size = preview.size()
        if size.width() <= 0 or size.height() <= 0:
            return

        # --- read next splash video frame as numpy BGR ---
        if getattr(self, "_splash_cap", None) is None:
            cap = self._open_splash_video()
            self._splash_cap = cap
            self._placeholder_size = None

        cap = self._splash_cap
        splash_bgr = None
        if cap is not None and cap.isOpened():
            ret, vid_frame = cap.read()
            if not ret:
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ret, vid_frame = cap.read()
            if ret:
                splash_bgr = vid_frame
                self._splash_bgr_last = splash_bgr
        if splash_bgr is None:
            splash_bgr = getattr(self, "_splash_bgr_last", None)

        opacity = getattr(self, "_splash_opacity", 1.0)
        frame_raw = getattr(self, "_frame_raw", None)

        # --- endpoints: pure splash or pure camera ---
        if opacity >= 1.0:
            if splash_bgr is not None:
                out = self._scale_to_label(splash_bgr, size)
                preview.setPixmap(self._np_to_pixmap(out, size))
            else:
                preview.setText("")
            return
        if opacity <= 0.0:
            if frame_raw is not None:
                out = self._scale_to_label(frame_raw, size)
                preview.setPixmap(self._np_to_pixmap(out, size))
            else:
                pix = QPixmap(size)
                pix.fill(QColor("#0A090A"))
                preview.setPixmap(pix)
            return

        # --- transition progress (0=splash, 1=camera) ---
        t = 1.0 - opacity
        # dir_t always goes 0→1 regardless of start/stop direction.
        # On Start: t goes 0→1. On Stop: t goes 1→0, so dir_t = 1-t goes 0→1.
        is_stopping = bool(getattr(self, "_stop_pending", False))
        dir_t = t if not is_stopping else (1.0 - t)
        eased = dir_t * dir_t * (3.0 - 2.0 * dir_t)  # smoothstep
        w, h = size.width(), size.height()

        # Scale both frames to label size
        splash_s = self._scale_to_label(splash_bgr, size) if splash_bgr is not None else None
        cam_s = self._scale_to_label(frame_raw, size) if frame_raw is not None else None

        # Start with black canvas
        out = np.zeros((h, w, 3), dtype=np.uint8)

        # --- draw splash layer ---
        if splash_s is not None:
            shifted = np.zeros_like(splash_s)
            if is_stopping:
                # Splash enters from RIGHT: at dir_t=0 it's off-screen right,
                # at dir_t=1 it's full screen at position 0.
                slide_px = int((1.0 - eased) * w)
                if slide_px < w:
                    n = max(0, w - slide_px)
                    shifted[:, slide_px:slide_px + n] = splash_s[:, :n]
            else:
                # Splash exits LEFT: at dir_t=0 full screen, at dir_t=1 off-screen left.
                slide_px = int(eased * w)
                if slide_px < w:
                    n = max(0, w - slide_px)
                    shifted[:, :n] = splash_s[:, slide_px:slide_px + n]

            out = np.maximum(out, shifted)

        # --- wave edge mask (multi-harmonic traveling wave) ---
        y_coords = np.arange(h, dtype=np.float32)
        base_edge = w * (1.0 - eased)

        # Amplitude: peaks at mid-transition, fades at start/end
        amp_envelope = np.sin(np.pi * dir_t)
        wave_amp = 50.0 * amp_envelope

        # Multi-harmonic wave: 3 overlapping sine waves at different frequencies
        # for a natural, organic ocean-like edge
        wave = (
            1.00 * np.sin(y_coords * 0.012 + dir_t * 10.0) +
            0.50 * np.sin(y_coords * 0.027 + dir_t * 14.0 + 1.7) +
            0.25 * np.sin(y_coords * 0.005 + dir_t * 6.0 + 3.1)
        )
        # Normalize to [-1, 1] and scale by amplitude
        wave = wave / (1.00 + 0.50 + 0.25)
        edge_x = base_edge + wave_amp * wave

        # Add a subtle vertical wave component for extra depth
        vert_wave = 12.0 * amp_envelope * np.sin(dir_t * 7.0 + y_coords * 0.003)
        edge_x = edge_x + vert_wave

        edge_x = np.clip(edge_x, 0, w)

        x_coords = np.arange(w, dtype=np.float32)[None, :]

        # Smooth blend zone: 16px gradient at the edge for anti-aliased transition
        blend_width = 16.0
        if is_stopping:
            # Splash enters from RIGHT: pixels RIGHT of edge_x are splash.
            dist = x_coords - edge_x[:, None]
            mask = np.clip((dist + blend_width) / (2.0 * blend_width), 0.0, 1.0)
        else:
            # Splash exits LEFT: pixels LEFT of edge_x are splash.
            dist = edge_x[:, None] - x_coords
            mask = np.clip((dist + blend_width) / (2.0 * blend_width), 0.0, 1.0)

        mask = mask.astype(np.float32)[..., None]

        # --- foam crest: lighter band at the wave edge ---
        foam_width = 6.0
        foam_mask = np.clip(
            1.0 - np.abs(dist) / foam_width, 0.0, 1.0
        ).astype(np.float32)[..., None]
        # Foam intensity peaks at mid-transition
        foam_intensity = 0.35 * amp_envelope
        foam_color = np.array([220, 230, 240], dtype=np.float32)  # light blue-white foam

        # --- secondary wave at different opacity (behind the main wave) ---
        secondary_amp = 25.0 * amp_envelope
        secondary_wave = (
            0.80 * np.sin(y_coords * 0.008 + dir_t * 7.0 + 2.0) +
            0.40 * np.sin(y_coords * 0.019 + dir_t * 11.0 + 0.5)
        )
        secondary_wave = secondary_wave / (0.80 + 0.40)
        secondary_edge = base_edge + secondary_amp * secondary_wave
        secondary_edge = np.clip(secondary_edge, 0, w)

        # Secondary mask (wider, more transparent)
        if is_stopping:
            sec_dist = x_coords - secondary_edge[:, None]
            sec_mask = np.clip((sec_dist + blend_width * 2) / (2.0 * blend_width * 2), 0.0, 1.0)
        else:
            sec_dist = secondary_edge[:, None] - x_coords
            sec_mask = np.clip((sec_dist + blend_width * 2) / (2.0 * blend_width * 2), 0.0, 1.0)

        sec_mask = sec_mask.astype(np.float32)[..., None]
        sec_opacity = 0.35  # secondary wave is semi-transparent

        # --- blend with opacity layers ---
        if cam_s is not None:
            # Start with camera
            blended = cam_s.astype(np.float32).copy()

            # Apply secondary wave (semi-transparent splash overlay)
            secondary_layer = out.astype(np.float32) * sec_mask * sec_opacity
            blended = blended * (1.0 - sec_mask * sec_opacity) + secondary_layer

            # Apply primary wave
            blended = (out.astype(np.float32) * mask +
                       blended * (1.0 - mask))

            # Add foam crest
            foam_layer = foam_color * foam_mask * foam_intensity
            blended = blended + foam_layer
            blended = np.clip(blended, 0, 255).astype(np.uint8)
        else:
            blended = out

        preview.setPixmap(self._np_to_pixmap(blended, size))

    def _scale_to_label(self, frame_bgr: np.ndarray, size) -> np.ndarray:
        """Resize a BGR numpy frame to the label size (keeping aspect, letterbox black)."""
        h, w = frame_bgr.shape[:2]
        lw, lh = size.width(), size.height()
        if h == lh and w == lw:
            return frame_bgr
        scale = min(lw / w, lh / h)
        nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        resized = cv2.resize(frame_bgr, (nw, nh), interpolation=cv2.INTER_AREA)
        canvas = np.zeros((lh, lw, 3), dtype=np.uint8)
        y0 = (lh - nh) // 2
        x0 = (lw - nw) // 2
        canvas[y0:y0 + nh, x0:x0 + nw] = resized
        return canvas

    def _np_to_pixmap(self, frame_bgr: np.ndarray, size) -> QPixmap:
        """Convert BGR numpy frame to QPixmap (letterboxed to label size)."""
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        h, w = rgb.shape[:2]
        img = QImage(rgb.data, w, h, w * 3, QImage.Format.Format_RGB888).copy()
        pix = QPixmap.fromImage(img)
        if size.width() > 0 and size.height() > 0:
            pix = pix.scaled(size, Qt.AspectRatioMode.KeepAspectRatio,
                             Qt.TransformationMode.SmoothTransformation)
        return pix

    def _show_preview_placeholder(self):
        """Fade the CARP splash art back in (used at startup and on stop)."""
        self._set_splash_target(1.0)
        self._showing_placeholder = True
        self._composite_preview()
