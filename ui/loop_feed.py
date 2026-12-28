"""Send the CARP loop video to others while the person still sees themselves.

When state["loop_to_others"] is on, the virtual camera and the /viewer stream
get the video. The preview in the app keeps showing the live camera.
"""

import os
import threading
import time

import cv2
import numpy as np

from app.config import HERE

_PATHS = (os.path.join(HERE, "Pics", "Preview1.mp4"),
          os.path.join(os.path.dirname(os.path.abspath(__file__)), "Preview1.mp4"))


class _LoopVideo:
    def __init__(self):
        self._lock = threading.Lock()  # worker and HTTP threads both read it
        self._cap = None
        self._frame = None
        self._next = 0.0

    def frame(self, width, height):
        """Current BGR frame at this size. Black (never the camera) on failure."""
        with self._lock:
            if self._cap is None:
                path = next((p for p in _PATHS if os.path.exists(p)), "")
                self._cap = cv2.VideoCapture(path)
            now = time.monotonic()
            if self._cap.isOpened() and now >= self._next:
                ok, frame = self._cap.read()
                if not ok:  # loop
                    self._cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ok, frame = self._cap.read()
                if ok:
                    self._frame = frame
                fps = self._cap.get(cv2.CAP_PROP_FPS) or 30.0
                self._next = max(self._next + 1.0 / fps, now)
            frame = self._frame
        out = np.zeros((height, width, 3), np.uint8)
        if frame is not None:  # fit inside, keeping the shape of the video
            h, w = frame.shape[:2]
            scale = min(width / w, height / h)
            nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
            x, y = (width - nw) // 2, (height - nh) // 2
            out[y:y + nh, x:x + nw] = cv2.resize(frame, (nw, nh))
        return out


LOOP_VIDEO = _LoopVideo()


class _LoopableCam:
    """Wraps the virtual camera and swaps the outgoing frame when asked."""

    def __init__(self, cam, state):
        self._cam, self._state = cam, state

    def send(self, rgb):
        if self._state.get("loop_to_others"):
            rgb = cv2.cvtColor(LOOP_VIDEO.frame(self._cam.width, self._cam.height),
                               cv2.COLOR_BGR2RGB)
        self._cam.send(rgb)

    def __getattr__(self, name):
        return getattr(self._cam, name)


def with_loop_feed(worker_class):
    class LoopWorker(worker_class):
        def _try_open_vcam(self, st, *args):
            cam = super()._try_open_vcam(st, *args)
            return None if cam is None else _LoopableCam(cam, st)

    return LoopWorker
