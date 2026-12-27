"""Theme definitions and helpers for the CARP Qt UI.

Two themes (``Default`` = sharp lo-fi monochrome CRT, ``Rounded Edges`` =
the original rounded dark UI) share one set of five customizable colors:
background, surface, text, accent and border. Each theme has its own
default palette; the color overrides apply on top of whichever theme is
selected.
"""

from PyQt6.QtGui import QColor

# Shared color slots and the default palette for the Default theme.
DEFAULT_CUSTOM_COLORS = {
    "bg": "#050505",
    "surface": "#0a0a0a",
    "text": "#b8b8b8",
    "accent": "#b8b8b8",
    "border": "#666666",
}

# Rounded Edges keeps the original rounded-UI palette by default.
ROUNDED_EDGES_COLORS = {
    "bg": "#0d0d0d",
    "surface": "#1a1a1a",
    "text": "#e0e0e0",
    "accent": "#ffffff",
    "border": "#333333",
}

THEME_DEFAULT_COLORS = {
    "Default": dict(DEFAULT_CUSTOM_COLORS),
    "Rounded Edges": dict(ROUNDED_EDGES_COLORS),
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


def _palette(colors):
    c = {k: _normalize_hex_color(colors.get(k), v) for k, v in DEFAULT_CUSTOM_COLORS.items()}
    c["hover"] = _mix_hex(c["surface"], c["accent"], 0.18)
    c["pressed"] = _mix_hex(c["bg"], "#000000", 0.55)
    c["selected"] = _mix_hex(c["surface"], c["accent"], 0.28)
    c["muted"] = _mix_hex(c["text"], c["bg"], 0.28)
    c["dim_border"] = _mix_hex(c["border"], c["bg"], 0.55)
    c["bright"] = _mix_hex(c["text"], "#ffffff", 0.35)
    c["input"] = _mix_hex(c["bg"], c["surface"], 0.35)
    c["accent_text"] = _contrast_text(c["accent"])
    return c


def _default_qss(c):
    """Sharp-cornered, dashed-border lo-fi monochrome CRT theme."""
    return f"""
/* CARP lo-fi monochrome / sketchy CRT aesthetic */
QMainWindow {{ background: {c['bg']}; color: {c['text']}; }}
QWidget {{ background: {c['bg']}; color: {c['text']}; }}
QLabel {{ color: {c['text']}; }}

QPushButton {{
    background: {c['surface']};
    color: {c['text']};
    border: 1px dashed {c['border']};
    border-radius: 0;
    padding: 6px 14px;
    min-height: 28px;
    font-size: 11px;
    font-family: "DejaVu Sans", sans-serif;
}}
QPushButton:hover {{ background: {c['hover']}; color: {c['bright']}; border: 1px dashed {c['accent']}; }}
QPushButton:pressed {{ background: {c['pressed']}; color: {c['bright']}; border: 1px solid {c['accent']}; }}
QPushButton:disabled {{ background: {c['bg']}; color: {c['dim_border']}; border: 1px dashed {c['dim_border']}; }}
QPushButton:checked {{ background: {c['accent']}; color: {c['accent_text']}; border: 1px solid {c['accent']}; }}

QTabWidget {{ border: none; }}
QTabWidget::pane {{ border: none; top: 0px; }}
QTabBar {{ background: transparent; border: none; }}
QTabBar::tab {{
    background: {c['bg']};
    color: {c['muted']};
    min-width: 72px;
    min-height: 32px;
    padding: 4px 14px;
    margin-right: 4px;
    border: 1px dashed {c['dim_border']};
    border-bottom: none;
    border-radius: 0;
    font-size: 10px;
    font-family: "DejaVu Sans", sans-serif;
}}
QTabBar::tab:hover {{ color: {c['text']}; border-color: {c['border']}; }}
QTabBar::tab:selected {{
    background: {c['surface']};
    color: {c['bright']};
    border: 1px dashed {c['accent']};
    border-bottom: 2px solid {c['accent']};
    margin-bottom: -1px;
}}

QLineEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox, QTableWidget {{
    background: {c['bg']};
    color: {c['text']};
    border: 1px dashed {c['border']};
    border-radius: 0;
    padding: 4px 8px;
    min-height: 26px;
    font-size: 11px;
}}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
    border: 1px solid {c['accent']};
}}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox::down-arrow {{ border: none; width: 0; height: 0; border-left: 4px solid transparent; border-right: 4px solid transparent; border-top: 4px solid {c['text']}; margin-right: 6px; }}
QHeaderView::section {{
    background: {c['surface']};
    color: {c['muted']};
    padding: 6px 8px;
    border: 1px dashed {c['dim_border']};
    border-bottom: none;
    font-size: 10px;
    font-weight: 600;
}}
QTableWidget::item:selected {{ background: {c['selected']}; color: {c['bright']}; }}
QTableWidget::item {{ padding: 4px; border-bottom: 1px solid {c['dim_border']}; }}

QFrame {{
    background: {c['bg']};
    border: 1px dashed {c['dim_border']};
    border-radius: 0;
}}
QScrollArea {{ background: {c['bg']}; border: none; }}

QCheckBox {{ spacing: 8px; color: {c['text']}; font-size: 11px; }}
QCheckBox::indicator {{
    background: {c['bg']};
    border: 1px dashed {c['border']};
    border-radius: 0;
    width: 16px; height: 16px;
}}
QCheckBox::indicator:checked {{ background: {c['accent']}; border: 1px solid {c['accent']}; }}
QCheckBox::indicator:hover {{ border-color: {c['accent']}; }}

QSlider::groove:horizontal {{ height: 1px; background: {c['border']}; border-radius: 0; }}
QSlider::sub-page:horizontal {{ background: {c['accent']}; }}
QSlider::handle:horizontal {{
    background: {c['accent']}; border: 1px solid {c['bg']}; border-radius: 0;
    width: 10px; height: 14px;
    margin: -6px 0;
}}
QSlider::handle:horizontal:hover {{ background: {c['bright']}; }}

QScrollBar:vertical {{ background: {c['bg']}; width: 8px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {c['dim_border']}; min-height: 24px; }}
QScrollBar::handle:vertical:hover {{ background: {c['border']}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{ background: {c['bg']}; height: 8px; margin: 0; }}
QScrollBar::handle:horizontal {{ background: {c['dim_border']}; min-width: 24px; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}

QStatusBar {{ background: {c['bg']}; color: {c['muted']}; border-top: 1px dashed {c['dim_border']}; padding: 4px; }}
QToolTip {{ background: {c['surface']}; color: {c['text']}; border: 1px dashed {c['border']}; padding: 4px 8px; }}

QAbstractItemView {{ selection-background-color: {c['selected']}; selection-color: {c['bright']}; }}
"""


def _rounded_edges_qss(c):
    """Original rounded dark UI theme."""
    return f"""
QMainWindow {{ background: {c['bg']}; color: {c['text']}; }}
QWidget {{ background: {c['bg']}; color: {c['text']}; }}
QLabel {{ color: {c['text']}; }}

QPushButton {{
    background: {c['surface']};
    color: {c['text']};
    border: 1px solid {c['border']};
    border-radius: 8px;
    padding: 6px 14px;
    min-height: 28px;
    font-size: 12px;
}}
QPushButton:hover {{ background: {c['hover']}; border-color: {c['accent']}; }}
QPushButton:pressed {{ background: {c['pressed']}; border-color: {c['accent']}; }}
QPushButton:disabled {{ background: {c['bg']}; color: {c['muted']}; border-color: {c['border']}; }}
QPushButton:checked {{ background: {c['accent']}; color: {c['accent_text']}; border: 1px solid {c['accent']}; }}

QTabWidget {{ border: none; }}
QTabWidget::pane {{ border: none; top: 0px; }}
QTabBar {{ background: transparent; border: none; }}
QTabBar::tab {{
    background: {c['surface']};
    color: {c['muted']};
    min-width: 72px;
    min-height: 34px;
    padding: 4px 14px;
    margin-right: 6px;
    border: 1px solid {c['border']};
    border-bottom: none;
    border-top-left-radius: 10px;
    border-top-right-radius: 10px;
    font-size: 12px;
}}
QTabBar::tab:hover {{ background: {c['hover']}; color: {c['text']}; border-color: {c['accent']}; }}
QTabBar::tab:selected {{
    background: {c['bg']};
    color: {c['accent']};
    border: 1px solid {c['border']};
    border-bottom: 2px solid {c['bg']};
    margin-bottom: -1px;
}}

QLineEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox, QTableWidget {{
    background: {c['input']};
    color: {c['text']};
    border: 1px solid {c['border']};
    border-radius: 6px;
    padding: 4px 8px;
    min-height: 26px;
}}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
    border-color: {c['accent']};
}}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox::down-arrow {{ border: none; width: 0; height: 0; border-left: 4px solid transparent; border-right: 4px solid transparent; border-top: 4px solid {c['text']}; margin-right: 6px; }}
QHeaderView::section {{
    background: {c['surface']};
    color: {c['text']};
    padding: 6px 8px;
    border: 1px solid {c['border']};
    border-bottom: none;
    font-size: 11px;
    font-weight: 600;
}}
QTableWidget::item:selected {{ background: {c['selected']}; color: {c['accent_text']}; }}
QTableWidget::item {{ padding: 4px; }}

QFrame {{
    background: {c['surface']};
    border: 1px solid {c['border']};
    border-radius: 10px;
}}
QScrollArea {{ background: {c['bg']}; border: none; }}

QCheckBox {{ spacing: 8px; color: {c['text']}; font-size: 12px; }}
QCheckBox::indicator {{
    background: {c['input']};
    border: 1px solid {c['border']};
    border-radius: 4px;
    width: 16px; height: 16px;
}}
QCheckBox::indicator:checked {{ background: {c['accent']}; border-color: {c['accent']}; }}
QCheckBox::indicator:hover {{ border-color: {c['accent']}; }}

QSlider::groove:horizontal {{ height: 5px; background: {c['dim_border']}; border-radius: 2px; }}
QSlider::handle:horizontal {{
    background: {c['accent']}; border-radius: 6px;
    width: 14px; height: 14px; margin: -5px 0;
}}
QSlider::handle:horizontal:hover {{ background: {c['bright']}; }}

QScrollBar:vertical {{ background: {c['bg']}; width: 10px; margin: 0; border-radius: 5px; }}
QScrollBar::handle:vertical {{ background: {c['dim_border']}; border-radius: 5px; min-height: 24px; }}
QScrollBar::handle:vertical:hover {{ background: {c['accent']}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{ background: {c['bg']}; height: 10px; margin: 0; border-radius: 5px; }}
QScrollBar::handle:horizontal {{ background: {c['dim_border']}; border-radius: 5px; min-width: 24px; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}

QStatusBar {{ background: {c['bg']}; color: {c['muted']}; border-top: 1px solid {c['border']}; padding: 4px; }}
QToolTip {{ background: {c['input']}; color: {c['text']}; border: 1px solid {c['border']}; border-radius: 4px; padding: 4px 8px; }}

QAbstractItemView {{ selection-background-color: {c['selected']}; selection-color: {c['accent_text']}; }}
"""


def _panel_qss(c, rounded: bool = False):
    """Styles for panel tabs, segmented switches and splitters."""
    rad = "10px" if rounded else "0"
    tab_rad = "15px" if rounded else "0"
    border = f"1px solid {c['border']}" if rounded else f"1px dashed {c['border']}"
    seg_bg = c["surface"] if rounded else c["bg"]
    return f"""
QTabWidget::pane {{ border: none; border-top: {border}; }}
QTabBar#panelTabs::tab {{
    background: transparent; color: {c['muted']}; border: none; border-radius: 0;
    border-bottom: 1px dashed transparent; padding: 5px 7px; margin: 0;
    min-width: 0; min-height: 16px; max-height: 18px; font-size: 10px;
    font-family: "DejaVu Sans", sans-serif;
}}
QTabBar#panelTabs::tab:hover {{ color: {c['text']}; border-bottom: 1px dashed {c['border']}; }}
QTabBar#panelTabs::tab:selected {{
    color: {c['bright']}; background: transparent; border: none;
    border-bottom: 2px solid {c['accent']};
}}
QPushButton {{ padding: 5px 10px; min-height: 16px; }}
QFrame#seg {{ background: {seg_bg}; border: {border}; border-radius: {rad}; }}
QFrame#seg QPushButton {{ background: transparent; border: none; border-radius: {rad}; color: {c['muted']}; padding: 3px 8px; min-width: 44px; }}
QFrame#seg QPushButton:hover {{ color: {c['text']}; }}
QFrame#seg QPushButton:checked, QFrame#seg QPushButton:checked:disabled {{ background: {c['accent']}; color: {c['accent_text']}; }}
QFrame#gside, QStackedWidget#gviews {{ background: transparent; border: none; }}
QLabel#gtitle {{ font-size: 12px; font-weight: bold; color: {c['text']}; }}
QFrame#seg[wide="true"] {{ border: {border}; border-radius: {tab_rad}; }}
QFrame#seg[wide="true"] QPushButton {{ border-radius: {tab_rad}; padding: 0; min-width: 0; min-height: 26px; }}
QFrame#gcard QLabel {{ font-size: 11px; font-weight: bold; color: {c['text']}; }}
QFrame#gcard QComboBox {{ border: {border}; border-radius: {tab_rad}; background: {seg_bg}; padding: 0 12px; min-height: 26px; }}
QSplitter {{ background: transparent; border: none; }}
QTabWidget QScrollArea, QScrollArea > QWidget#qt_scrollarea_viewport {{ background: transparent; border: none; }}
QTabWidget QStackedWidget {{ background: transparent; border: none; }}
QSplitter::handle {{ background: transparent; border-radius: 0; }}
QSplitter::handle:hover, QSplitter::handle:pressed {{ background: {c['border']}; }}
QToolTip {{
    background: {c['surface']}; color: {c['text']}; border: {border};
    padding: 0 3px; font-size: 9px;
}}
"""


def _extras_qss(c, rounded: bool = False):
    """Rules for named widgets that used to carry hardcoded inline styles."""
    preview_bg = _mix_hex(c["bg"], "#000000", 0.35 if rounded else 1.0)
    if not rounded:
        return f"""
QLabel#previewLabel, QLabel#previewThumb {{
    background-color: #000000; color: {c['muted']};
    border: 1px dashed {c['border']}; border-radius: 0;
}}
QLabel#pngThumb {{ border: 1px dashed {c['border']}; background: #000000; border-radius: 0; }}
QFrame#gpanel {{ background: {c['bg']}; border: 1px dashed {c['dim_border']}; border-radius: 0; }}
QFrame#gcard {{ background: transparent; border: 1px dashed {c['dim_border']}; border-radius: 0; }}
QFrame#gcard[active="true"] {{ background: {c['hover']}; border: 1px dashed {c['accent']}; border-radius: 0; }}
QFrame[selected="true"] {{ border: 1px dashed {c['accent']}; border-radius: 0; }}
QToolButton#actionPlus {{
    background: {c['surface']}; color: {c['text']};
    border: 1px dashed {c['border']}; border-left: none; border-radius: 0;
    padding: 0; font-size: 15px; font-weight: bold;
}}
QToolButton#actionPlus:hover, QToolButton#actionPlus:focus {{ background: {c['hover']}; color: {c['bright']}; }}
QComboBox#actionCombo {{ border-top-right-radius: 0; border-bottom-right-radius: 0; }}
QPushButton#colorSwatch {{ border: 1px dashed {c['border']}; border-radius: 0; padding: 4px 8px; }}
"""
    plus_bg = _mix_hex(c["border"], c["text"], 0.45)
    plus_hover = _mix_hex(c["border"], c["text"], 0.65)
    return f"""
QLabel#previewLabel, QLabel#previewThumb {{
    background-color: {preview_bg}; color: {c['muted']};
    border: 1px solid {c['border']}; border-radius: 8px;
}}
QLabel#pngThumb {{ border: 1px solid {c['border']}; background: {preview_bg}; border-radius: 8px; }}
QFrame#gpanel {{ background: {c['surface']}; border: none; border-radius: 28px; }}
QFrame#gcard {{ background: transparent; border: 1px solid transparent; border-radius: 22px; }}
QFrame#gcard[active="true"] {{ background: {c['selected']}; border: 1px solid {c['accent']}; border-radius: 22px; }}
QFrame[selected="true"] {{ border: 1px solid {c['accent']}; border-radius: 10px; }}
QToolButton#actionPlus {{
    background: {plus_bg}; color: {c['bright']};
    border: none;
    border-top-left-radius: 0; border-bottom-left-radius: 0;
    border-top-right-radius: 13px; border-bottom-right-radius: 13px;
    padding: 0; font-size: 15px; font-weight: bold;
}}
QToolButton#actionPlus:hover, QToolButton#actionPlus:focus {{ background: {plus_hover}; }}
QComboBox#actionCombo {{ border-top-right-radius: 0; border-bottom-right-radius: 0; }}
QPushButton#colorSwatch {{ border: 1px solid {c['border']}; border-radius: 4px; padding: 4px 8px; }}
"""


THEMES = {
    "Default": _default_qss(_palette(THEME_DEFAULT_COLORS["Default"])),
    "Rounded Edges": _rounded_edges_qss(_palette(THEME_DEFAULT_COLORS["Rounded Edges"])),
}

# Classic mode: slightly larger buttons / tabs for a denser "studio" feel.
CLASSIC_QSS_PATCH = """
/* Classic UI mode — slightly larger touch targets */
QPushButton { padding: 8px 18px; min-height: 32px; }
QTabBar::tab { min-width: 72px; min-height: 36px; padding: 5px 16px; margin-right: 6px; font-size: 10px; }
"""

# Active theme state (used by inline icons/color swatches that need the palette).
_ACTIVE_THEME = {"name": "Default", "colors": {}}


def _active_palette():
    return _palette(_resolved_colors(_ACTIVE_THEME["name"], _ACTIVE_THEME["colors"]))


def _resolved_colors(name, color_overrides=None):
    colors = dict(THEME_DEFAULT_COLORS.get(name, THEME_DEFAULT_COLORS["Default"]))
    if color_overrides:
        for key in DEFAULT_CUSTOM_COLORS:
            val = color_overrides.get(key)
            if val:
                colors[key] = val
    return colors


def theme_qss(name: str, color_overrides: dict | None = None) -> str:
    """Build the full QSS for ``name`` with optional shared color overrides."""
    if name not in THEMES:
        name = "Default"
    rounded = name == "Rounded Edges"
    _ACTIVE_THEME["name"] = name
    _ACTIVE_THEME["colors"] = dict(color_overrides or {})
    c = _palette(_resolved_colors(name, color_overrides))
    base = _rounded_edges_qss(c) if rounded else _default_qss(c)
    return (base + CLASSIC_QSS_PATCH + _panel_qss(c, rounded=rounded)
            + _extras_qss(c, rounded=rounded))
