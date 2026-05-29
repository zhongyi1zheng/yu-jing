# -*- coding: utf-8 -*-
"""连接页 - QQ 服务连接与登录等待"""

from datetime import datetime

from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTextEdit

from ..theme import (
    C_ACCENT,
    C_CARD,
    C_DANGER,
    C_SUBTEXT,
    C_SUCCESS,
    C_TEXT,
    C_WARN,
    FONT_MONO,
    btn_ghost_style,
    btn_style,
    hex_rgba,
    make_card,
    make_divider,
    make_label,
    textedit_style,
)
from ..threads import ConnectThread


class ConnectPage(QWidget):
    connected = pyqtSignal(object)
    go_home = pyqtSignal()

    def __init__(self, napcat_dir=None):
        super().__init__()
        self.napcat_dir = napcat_dir
        self._thread = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 32, 36, 32)
        layout.setSpacing(18)

        top = QHBoxLayout()
        top.addWidget(make_label("连接 QQ 服务", 28, True, C_TEXT))
        top.addStretch()
        back_btn = QPushButton("返回首页")
        back_btn.setFixedHeight(40)
        back_btn.setStyleSheet(btn_ghost_style(radius=14))
        back_btn.clicked.connect(self.go_home.emit)
        top.addWidget(back_btn)
        layout.addLayout(top)

        desc = QLabel(
            "系统会优先连接本地已运行的 QQ 导出服务；如果没检测到，会尝试自动启动 NapCat 并等待登录完成。"
        )
        desc.setWordWrap(True)
        desc.setStyleSheet(f"color: {C_SUBTEXT}; font-size: 13px; line-height: 1.8;")
        layout.addWidget(desc)
        layout.addWidget(make_divider())

        hero_card, hero_layout = make_card("连接状态", padding=(24, 22, 24, 24), variant="hero")
        self.status_icon = QLabel("○")
        self.status_icon.setAlignment(Qt.AlignCenter)
        self.status_icon.setStyleSheet(f"color: {C_WARN}; font-size: 48px; font-weight: 700;")
        hero_layout.addWidget(self.status_icon)

        self.status_text = make_label("点击开始连接以检测服务状态", 17, True, C_TEXT)
        self.status_text.setAlignment(Qt.AlignCenter)
        hero_layout.addWidget(self.status_text)

        self.status_subtext = QLabel("支持自动连接现有服务，也支持自动启动本地环境。")
        self.status_subtext.setAlignment(Qt.AlignCenter)
        self.status_subtext.setWordWrap(True)
        self.status_subtext.setStyleSheet(f"color: {C_SUBTEXT}; font-size: 12px; line-height: 1.7;")
        hero_layout.addWidget(self.status_subtext)
        layout.addWidget(hero_card)

        log_card, log_layout = make_card("实时日志", padding=(24, 22, 24, 24))
        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setStyleSheet(textedit_style(mono=True))
        self.log_box.setStyleSheet(
            self.log_box.styleSheet() + f"QTextEdit {{ font-size: 12px; color: {C_SUBTEXT}; }}"
        )
        log_layout.addWidget(self.log_box)
        layout.addWidget(log_card, 1)

        self.connect_btn = QPushButton("开始连接")
        self.connect_btn.setFixedHeight(46)
        self.connect_btn.setStyleSheet(btn_style(C_ACCENT, padding="10px 22px", radius=16))
        self.connect_btn.clicked.connect(self._start_connect)
        layout.addWidget(self.connect_btn, alignment=Qt.AlignLeft)

    def _log(self, msg: str):
        now = datetime.now().strftime("%H:%M:%S")
        self.log_box.append(f"[{now}]  {msg}")

    def _start_connect(self):
        self.connect_btn.setEnabled(False)
        self.status_icon.setText("◌")
        self.status_icon.setStyleSheet(f"color: {C_WARN}; font-size: 48px; font-weight: 700;")
        self.status_text.setText("正在连接服务…")
        self.status_text.setStyleSheet(f"color: {C_TEXT}; font-size: 17px; font-weight: 700;")
        self.status_subtext.setText("如果服务未运行，系统会尝试自动启动本地 QQ 环境。")

        self._thread = ConnectThread(self.napcat_dir)
        self._thread.log.connect(self._log)
        self._thread.done.connect(self._on_connected)
        self._thread.error.connect(self._on_error)
        self._thread.start()

    def _on_connected(self, qq):
        self.status_icon.setText("✓")
        self.status_icon.setStyleSheet(f"color: {C_SUCCESS}; font-size: 48px; font-weight: 700;")
        self.status_text.setText("服务连接成功")
        self.status_text.setStyleSheet(f"color: {C_SUCCESS}; font-size: 17px; font-weight: 700;")
        self.status_subtext.setText("正在进入目标选择页面。")
        QTimer.singleShot(700, lambda: self.connected.emit(qq))

    def _on_error(self, msg: str):
        self.status_icon.setText("×")
        self.status_icon.setStyleSheet(f"color: {C_DANGER}; font-size: 48px; font-weight: 700;")
        self.status_text.setText("连接失败")
        self.status_text.setStyleSheet(f"color: {C_DANGER}; font-size: 17px; font-weight: 700;")
        self.status_subtext.setText("请检查本地环境或日志后重试。")
        self._log(f"错误: {msg}")
        self.connect_btn.setEnabled(True)
