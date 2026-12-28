"""Soft (rounded) or Sharp (square, thin-lined) edges for the whole app."""

import re

from PyQt6.QtCore import QEvent, QObject
from PyQt6.QtWidgets import QApplication, QWidget

from ui.themes import _mix_hex

_RADIUS = re.compile(r"(border(?:-(?:top|bottom)-(?:left|right))?-radius\s*:\s*)[1-9]\d*px")


def _square(qss):
    return _RADIUS.sub(r"\g<1>0px", qss)


class _SharpFilter(QObject):
    """Some widgets carry their own stylesheet; square those too."""

    def eventFilter(self, obj, event):
        if event.type() in (QEvent.Type.Polish, QEvent.Type.StyleChange) and isinstance(obj, QWidget):
            self.square(obj)
        return False

    @staticmethod
    def square(widget):
        qss = widget.styleSheet()
        sharp = _square(qss)
        if sharp != qss:
            widget.setProperty("softQss", qss)
            widget.setProperty("sharpQss", sharp)
            widget.setStyleSheet(sharp)


_filter = None


def apply_edges(app, qss, colors, sharp):
    """Set the app stylesheet in the chosen edge style."""
    global _filter
    if _filter is not None:
        app.removeEventFilter(_filter)
        _filter = None
    if not sharp:
        app.setStyleSheet(qss)
        for w in QApplication.allWidgets():  # give widgets their round sheet back
            if w.property("sharpQss") and w.styleSheet() == w.property("sharpQss"):
                w.setStyleSheet(w.property("softQss"))
        return qss

    line = _mix_hex(colors["border"], colors["text"], 0.18)  # thin but visible
    qss = _square(qss) + f"""
QFrame {{ border-color: {line}; }}
QPushButton, QComboBox, QLineEdit, QSpinBox, QDoubleSpinBox, QToolButton#plusBtn,
QFrame#seg, QFrame#gcard QComboBox {{ border: 1px solid {line}; border-radius: 0px; }}
QFrame#seg QPushButton {{ border: none; border-radius: 0px; }}
QPushButton:hover, QComboBox:hover, QLineEdit:focus {{ border-color: {colors["text"]}; }}
"""
    app.setStyleSheet(qss)
    _filter = _SharpFilter(app)
    app.installEventFilter(_filter)
    for w in QApplication.allWidgets():
        _filter.square(w)
    return qss
