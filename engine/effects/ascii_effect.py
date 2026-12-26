"""ASCII effect for CARP.

Renders the entire camera frame as ASCII characters based on brightness.
Uses a pre-rendered character atlas for fast blitting instead of calling
cv2.putText per grid cell.
"""

import cv2
import numpy as np

from engine.effects.base import Effect

ASCII_RAMP = " .:-=+*#%@"
STEP_X = 5
STEP_Y = 6
CHAR_SCALE = 0.28
CHAR_THICKNESS = 1
BG_COLOR = (0, 0, 0)
ASCII_COLOR = (255, 255, 255)


class AsciiEffect(Effect):
    name = "ascii"

    def __init__(self):
        self.ramp = ASCII_RAMP
        self.step_x = STEP_X
        self.step_y = STEP_Y
        self.char_scale = CHAR_SCALE
        self.thickness = CHAR_THICKNESS
        self.color = ASCII_COLOR
        self.bg = BG_COLOR
        self.font = cv2.FONT_HERSHEY_SIMPLEX
        # Pre-render each character to a small bitmap (atlas) for fast blitting.
        self._atlas = {}
        cell_w = max(4, self.step_x)
        cell_h = max(4, self.step_y)
        for ch in self.ramp:
            bitmap = np.zeros((cell_h, cell_w), dtype=np.uint8)
            (tw, th), _ = cv2.getTextSize(ch, self.font, self.char_scale, self.thickness)
            tx = max(0, (cell_w - tw) // 2)
            ty = max(0, cell_h - max(1, th // 4))
            cv2.putText(bitmap, ch, (tx, ty), self.font, self.char_scale, 255,
                        self.thickness, cv2.LINE_AA)
            self._atlas[ch] = bitmap

    def apply(self, frame, background, person_mask, active, dt, raw_frame=None):
        if not active or frame is None:
            return frame

        h, w = frame.shape[:2]
        canvas = np.full((h, w, 3), self.bg, dtype=np.uint8)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        ys = np.arange(0, h, self.step_y)
        xs = np.arange(0, w, self.step_x)
        if ys.size == 0 or xs.size == 0:
            return canvas
        grid_y, grid_x = np.meshgrid(ys, xs, indexing="ij")

        brightness = gray[grid_y, grid_x].astype(np.float32)
        n = len(self.ramp)
        idx = (brightness * (n / 256.0)).astype(np.int32)
        np.clip(idx, 0, n - 1, out=idx)

        cell_w = max(4, self.step_x)
        cell_h = max(4, self.step_y)
        for ri in range(len(ys)):
            y0 = int(ys[ri])
            y1 = min(h, y0 + cell_h)
            if y1 <= y0:
                continue
            for ci in range(len(xs)):
                ch = self.ramp[int(idx[ri, ci])]
                if ch == " ":
                    continue
                bmp = self._atlas[ch]
                x0 = int(xs[ci])
                x1 = min(w, x0 + cell_w)
                if x1 <= x0:
                    continue
                bh = y1 - y0
                bw = x1 - x0
                region = canvas[y0:y1, x0:x1, :]
                bmp_region = bmp[:bh, :bw]
                mask = bmp_region > 128
                region[mask] = self.color

        return canvas
