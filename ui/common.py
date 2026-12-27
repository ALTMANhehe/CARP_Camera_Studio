"""Small widgets, helpers and styles shared by the UI files."""

from PyQt6.QtWidgets import (
    QHBoxLayout, QFrame, QSizePolicy,
)
from PyQt6.QtGui import (
    QPixmap, QPainter, QColor,
)
from PyQt6.QtCore import Qt
from PyQt6 import sip





def _widget_alive(widget) -> bool:
    """A deleted Qt wrapper still compares non-None, so ask sip directly."""
    if widget is None:
        return False
    try:
        return not sip.isdeleted(widget)
    except Exception:
        return False


def _tint_pixmap(pix: QPixmap, color_hex: str, size: int = 20) -> QPixmap:
    """Scale pixmap cleanly and tint non-transparent pixels to color_hex."""
    scaled = pix.scaled(
        size, size,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    tinted = QPixmap(scaled.size())
    tinted.fill(Qt.GlobalColor.transparent)

    painter = QPainter(tinted)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    painter.drawPixmap(0, 0, scaled)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    painter.fillRect(tinted.rect(), QColor(color_hex))
    painter.end()
    return tinted


class SegSwitch(QFrame):
    """A small row of buttons where the lit box shows the current choice."""

    def __init__(self, buttons):
        super().__init__()
        self.setObjectName("seg")
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        row = QHBoxLayout(self)
        row.setContentsMargins(2, 2, 2, 2)
        row.setSpacing(2)
        for b in buttons:
            b.setCheckable(True)
            row.addWidget(b)

    def make_wide(self):
        """Full-width pill: the choices share the space from end to end."""
        self.setProperty("wide", True)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(30)
        for i in range(self.layout().count()):
            btn = self.layout().itemAt(i).widget()
            btn.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            btn.setFixedHeight(26)
            self.layout().setStretch(i, 1)
