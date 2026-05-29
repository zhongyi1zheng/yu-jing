# -*- coding: utf-8 -*-
"""统计概览组件"""

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel

from ..theme import C_CARD_ALT, C_SUBTEXT, C_TEXT, C_ACCENT, C_BORDER, hex_rgba


class StatBar(QWidget):
    def __init__(self, label: str, value: str, color=None):
        super().__init__()
        color = color or C_ACCENT

        self.setStyleSheet(
            f"""
            QWidget {{
                background: {hex_rgba(C_CARD_ALT, 140)};
                border: 1px solid {hex_rgba(C_BORDER, 140)};
                border-radius: 16px;
            }}
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(4)

        label_widget = QLabel(label)
        label_widget.setStyleSheet(f"color: {C_SUBTEXT}; font-size: 11px; font-weight: 600;")

        value_widget = QLabel(value)
        value_widget.setStyleSheet(f"color: {color}; font-size: 18px; font-weight: 700;")

        layout.addWidget(label_widget)
        layout.addWidget(value_widget)
