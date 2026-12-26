"""ASCII effect for CARP.

Renders the entire camera frame as ASCII characters based on brightness.
Fully vectorized NumPy implementation: builds a glyph atlas once, then uses
fancy indexing to scatter characters across the frame without per-cell Python
loops.
"""

import cv2
import numpy as np

from engine.effects.base import Effect

ASCII_RAMP = ".:-=+*#%@"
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
        # Pre-render each character to a small bitmap atlas (shape: n_chars x cell_h x cell_w)
        cell_w = max(4, self.step_x)
        cell_h = max(4, self.step_y)
        self.cell_w = cell_w
        self.cell_h = cell_h
        self.glyphs = np.zeros((len(self.ramp), cell_h, cell_w), dtype=np.uint8)
        for i, ch in enumerate(self.ramp):
            bitmap = np.zeros((cell_h, cell_w), dtype=np.uint8)
            (tw, th), _ = cv2.getTextSize(ch, self.font, self.char_scale, self.thickness)
            tx = max(0, (cell_w - tw) // 2)
            ty = max(0, cell_h - max(1, th // 4))
            cv2.putText(bitmap, ch, (tx, ty), self.font, self.char_scale, 255,
                        self.thickness, cv2.LINE_AA)
            self.glyphs[i] = bitmap

    def apply(self, frame, background, person_mask, active, dt, raw_frame=None):
        if not active or frame is None:
            return frame

        h, w = frame.shape[:2]
        cell_h = self.cell_h
        cell_w = self.cell_w

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Dim the original frame so ASCII stands out, but never fully black.
        out = (frame.astype(np.float32) * 0.35).astype(np.uint8)

        ys = np.arange(0, h, cell_h)
        xs = np.arange(0, w, cell_w)
        if ys.size == 0 or xs.size == 0:
            return frame
        grid_y, grid_x = np.meshgrid(ys, xs, indexing="ij")

        brightness = gray[grid_y, grid_x].astype(np.float32)
        n = len(self.ramp)
        idx_grid = (brightness * (n / 256.0)).astype(np.int32)
        np.clip(idx_grid, 0, n - 1, out=idx_grid)

        ny, nx = idx_grid.shape

        # Repeat each cell's char index across its cell_h x cell_w block
        idx_full = np.repeat(np.repeat(idx_grid, cell_h, axis=0), cell_w, axis=1)
        # Crop/pad to actual frame size
        if idx_full.shape[0] > h:
            idx_full = idx_full[:h, :]
        if idx_full.shape[1] > w:
            idx_full = idx_full[:, :w]
        if idx_full.shape[0] < h:
            idx_full = np.pad(idx_full, ((0, h - idx_full.shape[0]), (0, 0)))
        if idx_full.shape[1] < w:
            idx_full = np.pad(idx_full, ((0, 0), (0, w - idx_full.shape[1])))

        # Within-cell coordinates for each output pixel
        Y, X = np.indices((h, w))
        local_y = Y % cell_h
        local_x = X % cell_w

        # Vectorized scatter: glyphs[char_idx, local_y, local_x]
        out_gray = self.glyphs[idx_full, local_y, local_x]
        mask = (out_gray > 128)[..., None]
        out = np.where(mask, self.color, out).astype(np.uint8)
        return out
