# -*- coding: utf-8 -*-
"""语镜 GUI - 主窗口与应用入口"""

import os
import sys
from pathlib import Path

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QPalette
from PyQt5.QtWidgets import QApplication, QHBoxLayout, QMainWindow, QStackedWidget, QStatusBar, QWidget

from .pages.analyze import AnalyzePage
from .pages.chat import ChatPage
from .pages.connect import ConnectPage
from .pages.home import HomePage
from .pages.result import ResultPage
from .pages.select import SelectPage
from .theme import C_ACCENT, C_BG, C_BORDER, C_CARD, C_CARD_ALT, C_PANEL, C_SUBTEXT, C_TEXT, GLOBAL_QSS
from .threads import FetchListThread
from .widgets.step_nav import StepNav

P_HOME = 0
P_CONNECT = 1
P_SELECT = 2
P_ANALYZE = 3
P_RESULT = 4
P_CHAT = 5


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("语镜 · QQ 人物画像工作台")
        self.resize(1320, 860)
        self.setMinimumSize(1080, 700)
        self.setStyleSheet(GLOBAL_QSS)

        script_dir = Path(__file__).parent.parent
        napcat_dirs = sorted(
            (
                path for path in script_dir.glob("NapCat-Framework-QCE*")
                if path.is_dir() and (path / "napiLoader.bat").exists()
            ),
            reverse=True,
        )
        self.napcat_dir = str(napcat_dirs[0]) if napcat_dirs else None

        central = QWidget()
        central.setObjectName("AppRoot")
        self.setCentralWidget(central)

        main_h = QHBoxLayout(central)
        main_h.setContentsMargins(0, 0, 0, 0)
        main_h.setSpacing(0)

        self.nav = StepNav()
        main_h.addWidget(self.nav)

        self.stack = QStackedWidget()
        self.stack.setStyleSheet("background: transparent;")
        main_h.addWidget(self.stack, 1)

        self.home_page = HomePage()
        self.connect_page = ConnectPage(self.napcat_dir)
        self.select_page = SelectPage()
        self.analyze_page = AnalyzePage()
        self.result_page = ResultPage()
        self.chat_page = ChatPage()

        self.stack.addWidget(self.home_page)
        self.stack.addWidget(self.connect_page)
        self.stack.addWidget(self.select_page)
        self.stack.addWidget(self.analyze_page)
        self.stack.addWidget(self.result_page)
        self.stack.addWidget(self.chat_page)

        self.nav.home_clicked.connect(self._go_home)
        self.nav.step_clicked.connect(self._on_nav_step_clicked)

        self.home_page.go_analyze.connect(lambda: self._go_to(P_CONNECT))
        self.home_page.go_chat.connect(self._on_home_chat)

        self.connect_page.connected.connect(self._on_connected)
        self.connect_page.go_home.connect(self._go_home)

        self.select_page.target_selected.connect(self._on_target)
        self.select_page.go_home.connect(self._go_home)

        self.analyze_page.finished.connect(self._on_analyzed)
        self.analyze_page.back_requested.connect(self._restart)

        self.result_page.restart.connect(self._restart)
        self.result_page.chat_requested.connect(self._on_result_chat)

        self.chat_page.back_requested.connect(self._on_chat_back)

        self.status_bar = QStatusBar()
        self.status_bar.setStyleSheet(
            f"""
            QStatusBar {{
                background: {C_PANEL};
                color: {C_SUBTEXT};
                font-size: 11px;
                border-top: 1px solid {C_BORDER};
                padding: 0 12px;
            }}
            """
        )
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("准备就绪")

        self._go_to(P_HOME)

    def _go_to(self, step: int):
        self.stack.setCurrentIndex(step)
        self.nav.set_step(step)

    def _on_nav_step_clicked(self, step: int):
        if step <= self.nav.current and step != P_CHAT:
            self._go_to(step)

    def _go_home(self):
        self.home_page._refresh()
        self._go_to(P_HOME)
        self.status_bar.showMessage("准备就绪")

    def _on_home_chat(self, persona_path: str, persona_name: str):
        self._chat_from = "home"
        self.chat_page.load(persona_path, persona_name)
        self._go_to(P_CHAT)
        self.status_bar.showMessage(f"正在模拟对话：{persona_name}")

    def _on_connected(self, qq):
        self.qq = qq
        self.status_bar.showMessage("QQ 服务已连接，正在加载好友和群聊列表…")
        self._go_to(P_SELECT)

        self._fetch_thread = FetchListThread(qq)
        self._fetch_thread.done.connect(self._on_lists_loaded)
        self._fetch_thread.error.connect(
            lambda e: self.status_bar.showMessage(f"加载列表失败：{e}")
        )
        self._fetch_thread.start()

    def _on_lists_loaded(self, friends, groups):
        self.friends = friends
        self.groups = groups
        self.select_page.load(self.qq, friends, groups)
        self.status_bar.showMessage(f"已加载 {len(friends)} 位好友，{len(groups)} 个群聊")

    def _on_target(self, is_group: bool, name: str, display: str):
        self.is_group = is_group
        self.target_name = display
        self.group_name = name
        self.status_bar.showMessage(f"开始分析：{display}")
        self._go_to(P_ANALYZE)
        lookup = display if is_group else name
        self.analyze_page.start(self.qq, is_group, lookup, name if is_group else None)

    def _on_analyzed(self, stats: dict, persona: str, saved_path: str):
        self._go_to(P_RESULT)
        self.result_page.load(stats, persona, saved_path, self.target_name)
        self.status_bar.showMessage(f"画像生成完成：{saved_path}")

    def _restart(self):
        self.select_page.load(self.qq, self.friends, self.groups)
        self._go_to(P_SELECT)
        self.status_bar.showMessage("请选择新的分析目标")

    def _on_result_chat(self, persona_path: str, target_name: str):
        self._chat_from = "result"
        self.chat_page.load(persona_path, target_name)
        self._go_to(P_CHAT)
        self.status_bar.showMessage(f"正在模拟对话：{target_name}")

    def _on_chat_back(self):
        if getattr(self, "_chat_from", "home") == "result":
            self._go_to(P_RESULT)
            self.status_bar.showMessage("画像已生成完成")
        else:
            self.home_page._refresh()
            self._go_to(P_HOME)
            self.status_bar.showMessage("准备就绪")


def main():
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stderr.reconfigure(encoding="utf-8")
        except Exception:
            pass
        os.system("chcp 65001 >nul 2>&1")

    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(C_BG))
    palette.setColor(QPalette.WindowText, QColor(C_TEXT))
    palette.setColor(QPalette.Base, QColor(C_CARD))
    palette.setColor(QPalette.AlternateBase, QColor(C_CARD_ALT))
    palette.setColor(QPalette.ToolTipBase, QColor(C_CARD_ALT))
    palette.setColor(QPalette.ToolTipText, QColor(C_TEXT))
    palette.setColor(QPalette.Text, QColor(C_TEXT))
    palette.setColor(QPalette.Button, QColor(C_CARD))
    palette.setColor(QPalette.ButtonText, QColor(C_TEXT))
    palette.setColor(QPalette.Highlight, QColor(C_ACCENT))
    palette.setColor(QPalette.HighlightedText, QColor("#07111c"))
    app.setPalette(palette)

    win = MainWindow()
    win.show()

    if sys.platform == "win32":
        try:
            import ctypes

            hwnd = int(win.winId())
            DWMWA_USE_IMMERSIVE_DARK_MODE = 20
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd,
                DWMWA_USE_IMMERSIVE_DARK_MODE,
                ctypes.byref(ctypes.c_int(1)),
                ctypes.sizeof(ctypes.c_int),
            )
        except Exception:
            pass

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
