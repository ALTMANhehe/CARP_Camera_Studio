"""Theme definitions and helpers for the CARP Qt UI.

Modernised dark themes: refined colour palettes, consistent spacing,
rounded cards, subtle hover/pressed states and focus rings. Nothing here
touches business logic — it is pure presentation.
"""

import re

from PyQt6.QtGui import QColor

# ---------------------------------------------------------------------------
# shared palette helpers
# ---------------------------------------------------------------------------

DEFAULT_CUSTOM_COLORS = {
    "bg": "#0B0C0C",
    "surface": "#0F1111",
    "active": "#464F4C",
    "passive": "#1C1D1D",
    "text": "#B1BCBD",
    "accent": "#1B2D30",
    "border": "#111516",
}


def _normalize_hex_color(value, fallback):
    try:
        c = QColor(str(value))
        if c.isValid():
            return c.name()
    except Exception:
        pass
    return fallback


def _mix_hex(a, b, t):
    ca, cb = QColor(a), QColor(b)
    t = max(0.0, min(1.0, float(t)))
    r = round(ca.red() * (1 - t) + cb.red() * t)
    g = round(ca.green() * (1 - t) + cb.green() * t)
    bch = round(ca.blue() * (1 - t) + cb.blue() * t)
    return QColor(r, g, bch).name()


def _contrast_text(color):
    c = QColor(color)
    lum = (0.299 * c.red() + 0.587 * c.green() + 0.114 * c.blue()) / 255.0
    return "#111111" if lum > 0.6 else "#f5f5f5"


def _build_custom_qss(colors):
    c = {k: _normalize_hex_color(colors.get(k), v) for k, v in DEFAULT_CUSTOM_COLORS.items()}
    bg = c["bg"]
    surface = c["surface"]
    text = c["text"]
    accent = c["accent"]
    border = c["border"]
    passive = c["passive"]
    passive_text = _contrast_text(passive)  # stays readable on any pick
    passive_hover = _mix_hex(passive, accent, 0.18)
    active = c["active"]
    active_text = _contrast_text(active)
    hover = _mix_hex(surface, accent, 0.18)
    pressed = _mix_hex(bg, "#000000", 0.35)
    selected = _mix_hex(surface, accent, 0.28)
    accent_text = _contrast_text(accent)
    muted = _mix_hex(text, bg, 0.55)
    groove = _mix_hex(border, bg, 0.25)
    return f"""
QMainWindow {{ background: {bg}; color: {text}; }}
QWidget {{ background: {bg}; color: {text}; }}
QLabel {{ color: {text}; }}

QPushButton {{
    background: {passive}; color: {passive_text};
    border: 1px solid {border}; border-radius: 8px;
    padding: 6px 14px; min-height: 28px; font-size: 12px;
}}
QPushButton:hover {{ background: {passive_hover}; border-color: {accent}; }}
QPushButton:pressed {{ background: {pressed}; border-color: {accent}; }}
QPushButton:disabled {{ background: {bg}; color: {muted}; border-color: {border}; }}
QPushButton:checked {{ background: {active}; color: {active_text}; border: 1px solid {active}; }}

QTabWidget {{ border: none; }}
QTabWidget::pane {{ border: none; top: 0px; }}
QTabBar {{ background: transparent; border: none; }}
QTabBar::tab {{
    background: {surface}; color: {muted};
    min-width: 72px; min-height: 34px;
    padding: 4px 14px; margin-right: 6px;
    border: 1px solid {border}; border-bottom: none;
    border-top-left-radius: 10px; border-top-right-radius: 10px;
    font-size: 12px;
}}
QTabBar::tab:hover {{ background: {hover}; color: {text}; border-color: {accent}; }}
QTabBar::tab:selected {{
    background: {bg}; color: {accent};
    border: 1px solid {accent};
    border-bottom: 2px solid {bg}; margin-bottom: -1px;
}}

QLineEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox, QTableWidget {{
    background: {bg}; color: {text};
    border: 1px solid {border}; border-radius: 6px;
    padding: 4px 8px; min-height: 26px;
}}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
    border-color: {accent};
}}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox::down-arrow {{ border: none; width: 0; height: 0;
    border-left: 4px solid transparent; border-right: 4px solid transparent;
    border-top: 4px solid {text}; margin-right: 6px; }}
QHeaderView::section {{
    background: {surface}; color: {text};
    padding: 6px 8px; border: 1px solid {border}; border-bottom: none;
    font-size: 11px; font-weight: 600;
}}
QTableWidget::item:selected {{ background: {selected}; color: {accent_text}; }}
QTableWidget::item {{ padding: 4px; }}

QFrame {{ background: {surface}; border: 1px solid {border}; border-radius: 10px; }}
QScrollArea {{ background: {bg}; border: none; }}

QCheckBox {{ spacing: 8px; color: {text}; font-size: 12px; }}
QCheckBox::indicator {{
    background: {bg}; border: 1px solid {border}; border-radius: 4px;
    width: 16px; height: 16px;
}}
QCheckBox::indicator:checked {{ background: {accent}; border-color: {accent}; }}
QCheckBox::indicator:hover {{ border-color: {accent}; }}

QSlider::groove:horizontal {{ height: 5px; background: {groove}; border-radius: 2px; }}
QSlider::handle:horizontal {{
    background: {accent}; border-radius: 6px;
    width: 14px; height: 14px; margin: -5px 0;
}}
QSlider::handle:horizontal:hover {{ background: {accent}; }}

QScrollBar:vertical {{ background: {bg}; width: 10px; margin: 0; border-radius: 5px; }}
QScrollBar::handle:vertical {{ background: {border}; border-radius: 5px; min-height: 24px; }}
QScrollBar::handle:vertical:hover {{ background: {accent}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{ background: {bg}; height: 10px; margin: 0; border-radius: 5px; }}
QScrollBar::handle:horizontal {{ background: {border}; border-radius: 5px; min-width: 24px; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}

QStatusBar {{ background: {bg}; color: {muted}; border-top: 1px solid {border}; padding: 4px; }}
QToolTip {{ background: {surface}; color: {text}; border: 1px solid {border}; border-radius: 4px; padding: 4px 8px; }}

QAbstractItemView {{ selection-background-color: {selected}; selection-color: {accent_text}; }}
"""


def _button_state_qss(colors):
    """Active / passive colors for switches and +. Goes after PANEL_QSS."""
    passive, active = colors["passive"], colors["active"]
    off, on = _contrast_text(passive), _contrast_text(active)
    return f"""
QFrame#seg QPushButton {{ background: {passive}; color: {off}; }}
QFrame#seg QPushButton:hover {{ color: {off}; }}
QFrame#seg QPushButton:checked, QFrame#seg QPushButton:checked:disabled {{ background: {active}; color: {on}; }}
QToolButton#plusBtn {{ background: {passive}; color: {off}; border: 1px solid #59585A;
    padding: 0; font-size: 15px; font-weight: bold;
    border-top-right-radius: 6px; border-bottom-right-radius: 6px; }}
QToolButton#plusBtn[on="true"] {{ background: {active}; color: {on}; border-color: {active}; }}
"""


# Classic mode: slightly larger buttons / tabs for a denser "studio" feel.
CLASSIC_QSS_PATCH = """
/* Classic UI mode — slightly larger touch targets */
QPushButton { padding: 8px 18px; min-height: 34px; }
QTabBar::tab { min-width: 72px; min-height: 38px; padding: 5px 16px; margin-right: 8px; border-radius: 12px; font-size: 11px; }
"""