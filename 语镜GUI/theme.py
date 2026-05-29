# -*- coding: utf-8 -*-
"""语镜 GUI - 统一主题、通用样式与视觉辅助函数"""

from PyQt5.QtWidgets import QLabel, QFrame, QVBoxLayout

# 主色板
C_BG = "#08111c"
C_PANEL = "#0d1722"
C_CARD = "#111d2a"
C_CARD_ALT = "#162334"
C_BORDER = "#223447"
C_BORDER_SOFT = "#1a2a3a"
C_ACCENT = "#20d3c2"
C_ACCENT2 = "#7ba9ff"
C_SUCCESS = "#2dc98d"
C_WARN = "#f0bc5d"
C_DANGER = "#ef6b73"
C_TEXT = "#ecf3ff"
C_SUBTEXT = "#8ea3ba"
C_INACTIVE = "#526579"
C_MUTED = "#c6d6ea"

FONT_MAIN = "Microsoft YaHei UI"
FONT_MONO = "Consolas"


def _rgb(hex_color: str) -> tuple[int, int, int]:
    value = hex_color.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def hex_rgba(hex_color: str, alpha: int) -> str:
    r, g, b = _rgb(hex_color)
    return f"rgba({r}, {g}, {b}, {alpha})"


def _darken(hex_color: str, factor: float = 0.88) -> str:
    r, g, b = _rgb(hex_color)
    r = max(0, min(255, int(r * factor)))
    g = max(0, min(255, int(g * factor)))
    b = max(0, min(255, int(b * factor)))
    return f"#{r:02x}{g:02x}{b:02x}"


def _lighten(hex_color: str, factor: float = 1.12) -> str:
    r, g, b = _rgb(hex_color)
    r = max(0, min(255, int(r * factor)))
    g = max(0, min(255, int(g * factor)))
    b = max(0, min(255, int(b * factor)))
    return f"#{r:02x}{g:02x}{b:02x}"


GLOBAL_QSS = f"""
QWidget {{
    color: {C_TEXT};
    font-family: "{FONT_MAIN}";
    font-size: 13px;
}}
QWidget#AppRoot {{
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:1,
        stop:0 {C_BG},
        stop:0.55 {C_PANEL},
        stop:1 #09131f
    );
}}
QToolTip {{
    background: {C_CARD_ALT};
    color: {C_TEXT};
    border: 1px solid {C_BORDER};
    border-radius: 10px;
    padding: 6px 10px;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 4px 0 4px 0;
}}
QScrollBar::handle:vertical {{
    background: {hex_rgba(C_SUBTEXT, 120)};
    border-radius: 5px;
    min-height: 32px;
}}
QScrollBar::handle:vertical:hover {{
    background: {hex_rgba(C_ACCENT, 170)};
}}
QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {{
    height: 0;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 10px;
    margin: 0 4px 0 4px;
}}
QScrollBar::handle:horizontal {{
    background: {hex_rgba(C_SUBTEXT, 120)};
    border-radius: 5px;
    min-width: 32px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {hex_rgba(C_ACCENT, 170)};
}}
QScrollBar::add-line:horizontal,
QScrollBar::sub-line:horizontal {{
    width: 0;
}}
QSplitter::handle {{
    background: {hex_rgba(C_BORDER, 110)};
    width: 1px;
    height: 1px;
}}
QStatusBar::item {{
    border: none;
}}
"""


def btn_style(
    bg=C_ACCENT,
    hover=None,
    text=None,
    radius=14,
    padding="10px 18px",
    font_size="13px",
    border=None,
    weight=600,
):
    if text is None:
        if bg in (C_ACCENT, C_ACCENT2, C_WARN, C_SUCCESS):
            text = "#07111c"
        else:
            text = C_TEXT
    if hover is None:
        hover = _lighten(bg, 1.08)
    if border is None:
        border = _darken(bg, 0.9) if bg not in (C_CARD, C_PANEL) else C_BORDER
    return f"""
    QPushButton {{
        background: {bg};
        color: {text};
        border: 1px solid {border};
        border-radius: {radius}px;
        padding: {padding};
        font-size: {font_size};
        font-weight: {weight};
    }}
    QPushButton:hover {{
        background: {hover};
        border-color: {_lighten(border, 1.05)};
    }}
    QPushButton:pressed {{
        background: {_darken(bg, 0.85)};
        border-color: {_darken(border, 0.88)};
    }}
    QPushButton:disabled {{
        background: {C_BORDER_SOFT};
        color: {C_INACTIVE};
        border-color: {C_BORDER_SOFT};
    }}
    """


def btn_ghost_style(accent=C_ACCENT, radius=14, padding="10px 16px", font_size="13px"):
    return f"""
    QPushButton {{
        background: {hex_rgba(C_CARD_ALT, 90)};
        color: {C_TEXT};
        border: 1px solid {C_BORDER};
        border-radius: {radius}px;
        padding: {padding};
        font-size: {font_size};
        font-weight: 600;
    }}
    QPushButton:hover {{
        border-color: {accent};
        color: {accent};
        background: {hex_rgba(C_CARD_ALT, 160)};
    }}
    QPushButton:pressed {{
        background: {C_CARD_ALT};
    }}
    QPushButton:disabled {{
        background: {hex_rgba(C_CARD_ALT, 70)};
        color: {C_INACTIVE};
        border-color: {C_BORDER_SOFT};
    }}
    """


def input_style(radius=14, padding="10px 14px"):
    return f"""
    QLineEdit, QTextEdit {{
        background: {hex_rgba(C_CARD_ALT, 150)};
        color: {C_TEXT};
        border: 1px solid {C_BORDER};
        border-radius: {radius}px;
        padding: {padding};
        selection-background-color: {C_ACCENT2};
        selection-color: #07111c;
    }}
    QLineEdit:focus, QTextEdit:focus {{
        border-color: {C_ACCENT};
        background: {hex_rgba(C_CARD_ALT, 200)};
    }}
    QLineEdit::placeholder, QTextEdit[placeholderText] {{
        color: {C_INACTIVE};
    }}
    """


def combo_style(radius=14, padding="10px 14px"):
    return f"""
    QComboBox {{
        background: {hex_rgba(C_CARD_ALT, 150)};
        color: {C_TEXT};
        border: 1px solid {C_BORDER};
        border-radius: {radius}px;
        padding: {padding};
        min-width: 180px;
    }}
    QComboBox:hover {{
        border-color: {C_ACCENT};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 28px;
    }}
    QComboBox QAbstractItemView {{
        background: {C_CARD_ALT};
        color: {C_TEXT};
        border: 1px solid {C_BORDER};
        outline: 0;
        selection-background-color: {C_ACCENT2};
        selection-color: #07111c;
    }}
    """


def textedit_style(mono=False, radius=16, padding="12px 14px"):
    font_family = FONT_MONO if mono else FONT_MAIN
    return f"""
    QTextEdit {{
        background: {hex_rgba(C_CARD_ALT, 150)};
        color: {C_TEXT};
        border: 1px solid {C_BORDER};
        border-radius: {radius}px;
        padding: {padding};
        font-family: "{font_family}";
        selection-background-color: {C_ACCENT2};
        selection-color: #07111c;
    }}
    QTextEdit:focus {{
        border-color: {C_ACCENT};
    }}
    """


def list_style(item_height=48, selected=C_ACCENT2, radius=16):
    return f"""
    QListWidget {{
        background: {hex_rgba(C_CARD_ALT, 130)};
        border: 1px solid {C_BORDER};
        border-radius: {radius}px;
        outline: 0;
        padding: 6px;
    }}
    QListWidget::item {{
        min-height: {item_height}px;
        padding: 0 14px;
        color: {C_TEXT};
        border: 1px solid transparent;
        border-radius: 12px;
        margin: 2px 0;
    }}
    QListWidget::item:hover:!selected {{
        background: {hex_rgba(C_ACCENT, 30)};
        border-color: {hex_rgba(C_ACCENT, 70)};
    }}
    QListWidget::item:selected {{
        background: {hex_rgba(selected, 65)};
        color: {C_TEXT};
        border-color: {selected};
    }}
    """


def radio_style():
    return f"""
    QRadioButton {{
        color: {C_TEXT};
        font-size: 13px;
        spacing: 8px;
    }}
    QRadioButton::indicator {{
        width: 18px;
        height: 18px;
        border-radius: 9px;
        border: 2px solid {C_BORDER};
        background: {C_PANEL};
    }}
    QRadioButton::indicator:checked {{
        border-color: {C_ACCENT};
        background: {C_ACCENT};
    }}
    """


def progress_style():
    return f"""
    QProgressBar {{
        background: {hex_rgba(C_CARD_ALT, 120)};
        border: 1px solid {C_BORDER};
        border-radius: 9px;
        text-align: center;
        color: {C_TEXT};
    }}
    QProgressBar::chunk {{
        background: qlineargradient(
            x1:0, y1:0, x2:1, y2:0,
            stop:0 {C_ACCENT},
            stop:1 {C_ACCENT2}
        );
        border-radius: 8px;
    }}
    """


def badge_style(bg=None, fg=None, border=None, radius=10, padding="4px 10px"):
    bg = bg or hex_rgba(C_ACCENT, 36)
    fg = fg or C_TEXT
    border = border or hex_rgba(C_ACCENT, 90)
    return (
        f"background: {bg}; color: {fg}; border: 1px solid {border}; "
        f"border-radius: {radius}px; padding: {padding};"
    )


def make_label(text, size=13, bold=False, color=None):
    label = QLabel(text)
    weight = 700 if bold else 400
    label.setStyleSheet(
        f"color: {color or C_TEXT}; font-size: {size}px; font-weight: {weight}; background: transparent;"
    )
    return label


def make_card(title=None, subtitle=None, padding=(24, 22, 24, 22), variant="default"):
    card = QFrame()
    card.setObjectName("SurfaceCard")
    if variant == "hero":
        background = (
            "qlineargradient(x1:0, y1:0, x2:1, y2:1, "
            f"stop:0 {hex_rgba(C_ACCENT, 34)}, "
            f"stop:0.3 {C_CARD_ALT}, "
            f"stop:1 {C_PANEL})"
        )
        border = hex_rgba(C_ACCENT, 90)
    else:
        background = (
            "qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            f"stop:0 {C_CARD_ALT}, stop:1 {C_CARD})"
        )
        border = C_BORDER
    card.setStyleSheet(
        f"""
        QFrame#SurfaceCard {{
            background: {background};
            border: 1px solid {border};
            border-radius: 22px;
        }}
        """
    )

    layout = QVBoxLayout(card)
    layout.setContentsMargins(*padding)
    layout.setSpacing(12)

    if title:
        title_label = QLabel(title)
        title_label.setStyleSheet(
            f"color: {C_SUBTEXT}; font-size: 11px; font-weight: 700; text-transform: uppercase;"
        )
        layout.addWidget(title_label)
    if subtitle:
        subtitle_label = QLabel(subtitle)
        subtitle_label.setWordWrap(True)
        subtitle_label.setStyleSheet(f"color: {C_SUBTEXT}; font-size: 12px;")
        layout.addWidget(subtitle_label)
    return card, layout


def make_divider():
    divider = QFrame()
    divider.setFrameShape(QFrame.HLine)
    divider.setStyleSheet(
        f"background: {hex_rgba(C_BORDER, 140)}; max-height: 1px; border: none;"
    )
    return divider
