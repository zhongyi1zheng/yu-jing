# -*- coding: utf-8 -*-
"""左侧步骤导航"""

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame

from ..theme import (
    C_PANEL,
    C_CARD_ALT,
    C_BORDER,
    C_ACCENT,
    C_ACCENT2,
    C_SUCCESS,
    C_INACTIVE,
    C_SUBTEXT,
    C_TEXT,
    C_MUTED,
    hex_rgba,
    _lighten,
    badge_style,
)


class _StepItem(QWidget):
    clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCursor(Qt.PointingHandCursor)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class StepNav(QWidget):
    STEPS = ["首页", "连接服务", "选择目标", "分析中", "画像结果"]
    home_clicked = pyqtSignal()
    step_clicked = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current = 0
        self.setFixedWidth(238)
        self.setStyleSheet(
            f"""
            StepNav {{
                background: qlineargradient(
                    x1:0, y1:0, x2:0, y2:1,
                    stop:0 {C_PANEL},
                    stop:1 {C_CARD_ALT}
                );
                border-right: 1px solid {hex_rgba(C_BORDER, 150)};
            }}
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 24, 20, 20)
        layout.setSpacing(0)

        logo_btn = QPushButton("语镜")
        logo_btn.setFlat(True)
        logo_btn.setCursor(Qt.PointingHandCursor)
        logo_btn.setStyleSheet(
            f"""
            QPushButton {{
                color: {C_TEXT};
                font-size: 30px;
                font-weight: 700;
                letter-spacing: 4px;
                text-align: left;
                border: none;
                background: transparent;
                padding: 0;
            }}
            QPushButton:hover {{
                color: {_lighten(C_ACCENT, 1.15)};
            }}
            """
        )
        logo_btn.clicked.connect(self.home_clicked.emit)
        layout.addWidget(logo_btn)

        product = QLabel("PERSONA RESPONSE STUDIO")
        product.setStyleSheet(
            f"color: {C_SUBTEXT}; font-size: 10px; letter-spacing: 2px; padding-top: 2px;"
        )
        layout.addWidget(product)

        badge = QLabel("QQ Chat Portrait")
        badge.setStyleSheet(
            badge_style(
                bg=hex_rgba(C_ACCENT, 28),
                fg=C_MUTED,
                border=hex_rgba(C_ACCENT, 80),
                padding="5px 10px",
            )
        )
        badge.setAlignment(Qt.AlignCenter)
        badge.setFixedWidth(126)
        layout.addSpacing(14)
        layout.addWidget(badge, alignment=Qt.AlignLeft)

        intro = QLabel("从聊天记录生成可复用的人设，再进入模拟对话。")
        intro.setWordWrap(True)
        intro.setStyleSheet(
            f"color: {C_SUBTEXT}; font-size: 12px; line-height: 1.6; padding: 14px 0 18px 0;"
        )
        layout.addWidget(intro)

        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet(f"background: {hex_rgba(C_BORDER, 160)}; border: none;")
        layout.addWidget(line)
        layout.addSpacing(18)

        section = QLabel("Workflow")
        section.setStyleSheet(f"color: {C_INACTIVE}; font-size: 11px; font-weight: 700;")
        layout.addWidget(section)
        layout.addSpacing(8)

        self.step_btns = []
        for i, name in enumerate(self.STEPS):
            item = self._make_step_btn(i, name)
            layout.addWidget(item)
            self.step_btns.append(item)

        layout.addStretch()

        footer = QLabel("Built for fast persona iteration")
        footer.setWordWrap(True)
        footer.setStyleSheet(f"color: {C_INACTIVE}; font-size: 11px; padding-top: 18px;")
        layout.addWidget(footer)

    def _make_step_btn(self, idx: int, name: str) -> _StepItem:
        item = _StepItem()
        item.setObjectName(f"step_{idx}")
        item.setMinimumHeight(66)
        item.clicked.connect(lambda i=idx: self.step_clicked.emit(i))

        row = QHBoxLayout(item)
        row.setContentsMargins(14, 10, 14, 10)
        row.setSpacing(12)

        bubble = QLabel(f"{idx + 1:02d}")
        bubble.setFixedSize(36, 36)
        bubble.setAlignment(Qt.AlignCenter)
        bubble.setObjectName(f"bubble_{idx}")

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(2)

        title = QLabel(name)
        title.setObjectName(f"title_{idx}")

        state = QLabel("等待")
        state.setObjectName(f"state_{idx}")

        text_col.addWidget(title)
        text_col.addWidget(state)

        row.addWidget(bubble)
        row.addLayout(text_col)
        row.addStretch()

        self._update_step_style(item, idx, False)
        return item

    def _update_step_style(self, item: _StepItem, idx: int, active: bool):
        done = idx < self.current
        if active:
            bg = hex_rgba(C_ACCENT, 18)
            border = C_ACCENT
            bubble_bg = hex_rgba(C_ACCENT, 230)
            bubble_fg = "#07111c"
            title_color = C_TEXT
            sub_color = C_ACCENT
            sub_text = "当前步骤"
        elif done:
            bg = hex_rgba(C_SUCCESS, 10)
            border = hex_rgba(C_SUCCESS, 90)
            bubble_bg = hex_rgba(C_SUCCESS, 220)
            bubble_fg = "#07111c"
            title_color = C_TEXT
            sub_color = C_SUCCESS
            sub_text = "已完成"
        else:
            bg = "transparent"
            border = "transparent"
            bubble_bg = hex_rgba(C_BORDER, 150)
            bubble_fg = C_SUBTEXT
            title_color = C_SUBTEXT
            sub_color = C_INACTIVE
            sub_text = "等待中"

        item.setStyleSheet(
            f"""
            QWidget#{item.objectName()} {{
                background: {bg};
                border: 1px solid {border};
                border-radius: 18px;
            }}
            """
        )

        bubble = item.findChild(QLabel, f"bubble_{idx}")
        bubble.setStyleSheet(
            f"""
            background: {bubble_bg};
            color: {bubble_fg};
            border-radius: 18px;
            font-size: 12px;
            font-weight: 700;
            """
        )

        title = item.findChild(QLabel, f"title_{idx}")
        title.setStyleSheet(f"color: {title_color}; font-size: 13px; font-weight: 700;")

        state = item.findChild(QLabel, f"state_{idx}")
        state.setText(sub_text)
        state.setStyleSheet(f"color: {sub_color}; font-size: 11px;")

    def set_step(self, step: int):
        self.current = step
        for i, btn in enumerate(self.step_btns):
            self._update_step_style(btn, i, i == step)
