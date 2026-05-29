# -*- coding: utf-8 -*-
"""聊天页 - 多轮对话 + 剪贴板快速回复"""

from datetime import datetime
from pathlib import Path

from PyQt5.QtCore import QEvent, Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QTextCursor
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTextEdit

from ..theme import (
    C_ACCENT,
    C_ACCENT2,
    C_CARD_ALT,
    C_INACTIVE,
    C_SUBTEXT,
    C_SUCCESS,
    C_TEXT,
    C_WARN,
    btn_ghost_style,
    btn_style,
    hex_rgba,
    make_card,
    make_divider,
    make_label,
    textedit_style,
    badge_style,
)
from ..threads import ChatThread

CHAT_SYSTEM = """你会收到别人发来的消息。请完全以系统提示词中描述的人物身份、性格、语言风格来回复。保持人物一致性。回复长度参考该人物的聊天习惯。只输出回复内容，不要加任何前缀、引号或说明。"""


class ChatPage(QWidget):
    back_requested = pyqtSignal()

    def __init__(self):
        super().__init__()
        self._persona_path = ""
        self._persona_name = ""
        self._system_prompt = ""
        self._history = []
        self._chat_thread = None
        self._clipboard_timer = QTimer(self)
        self._clipboard_timer.setInterval(1500)
        self._clipboard_timer.timeout.connect(self._poll_clipboard)
        self._clipboard_last = ""

        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 32, 36, 32)
        layout.setSpacing(16)

        top_row = QHBoxLayout()
        self.back_btn = QPushButton("返回")
        self.back_btn.setFixedHeight(40)
        self.back_btn.setStyleSheet(btn_ghost_style(radius=14))
        self.back_btn.clicked.connect(self.back_requested.emit)
        top_row.addWidget(self.back_btn)

        self.page_title = make_label("模拟对话", 28, True)
        top_row.addStretch()
        top_row.addWidget(self.page_title)
        top_row.addStretch()

        self.clear_btn = QPushButton("清空上下文")
        self.clear_btn.setFixedHeight(40)
        self.clear_btn.setStyleSheet(btn_ghost_style(C_ACCENT2, radius=14))
        self.clear_btn.clicked.connect(self._clear_context)
        top_row.addWidget(self.clear_btn)
        layout.addLayout(top_row)
        layout.addWidget(make_divider())

        hero_card, hero_layout = make_card("会话状态", padding=(24, 22, 24, 22), variant="hero")
        hero_row = QHBoxLayout()
        hero_row.setSpacing(12)

        self.mode_badge = QLabel("普通输入模式")
        self.mode_badge.setStyleSheet(
            badge_style(
                bg=hex_rgba(C_ACCENT2, 22),
                fg=C_TEXT,
                border=hex_rgba(C_ACCENT2, 80),
                padding="6px 12px",
            )
        )
        self.mode_badge.setFixedHeight(30)
        self.mode_badge.setAlignment(Qt.AlignCenter)
        hero_row.addWidget(self.mode_badge, alignment=Qt.AlignLeft)
        hero_row.addStretch()

        self.clipboard_btn = QPushButton("开启剪贴板监听")
        self.clipboard_btn.setCheckable(True)
        self.clipboard_btn.setFixedHeight(40)
        self.clipboard_btn.setStyleSheet(btn_style(C_WARN, padding="10px 16px", radius=14))
        self.clipboard_btn.clicked.connect(self._toggle_clipboard)
        hero_row.addWidget(self.clipboard_btn)
        hero_layout.addLayout(hero_row)

        hint = QLabel("监听模式会持续检查剪贴板内容，一旦检测到新消息就会自动生成回复并写回剪贴板。")
        hint.setWordWrap(True)
        hint.setStyleSheet(f"color: {C_SUBTEXT}; font-size: 12px; line-height: 1.7;")
        hero_layout.addWidget(hint)
        layout.addWidget(hero_card)

        chat_card, chat_layout = make_card("聊天记录", padding=(24, 22, 24, 24))
        self.chat_log = QTextEdit()
        self.chat_log.setReadOnly(True)
        self.chat_log.setStyleSheet(textedit_style(radius=18, padding="14px 16px"))
        self.chat_log.setStyleSheet(
            self.chat_log.styleSheet() + f"QTextEdit {{ font-size: 13px; line-height: 1.75; }}"
        )
        chat_layout.addWidget(self.chat_log)
        layout.addWidget(chat_card, 1)

        input_card, input_layout = make_card("发送消息", padding=(24, 22, 24, 24))
        self.input_box = QTextEdit()
        self.input_box.setFixedHeight(92)
        self.input_box.setPlaceholderText("输入对方发来的消息，按 Ctrl+Enter 发送。")
        self.input_box.setStyleSheet(textedit_style(radius=16, padding="12px 14px"))
        self.input_box.installEventFilter(self)
        input_layout.addWidget(self.input_box)

        action_row = QHBoxLayout()
        action_row.setSpacing(12)
        tip = make_label("支持多轮上下文；每次回复也会自动写回剪贴板。", 11, color=C_INACTIVE)
        action_row.addWidget(tip)
        action_row.addStretch()
        self.send_btn = QPushButton("发送并生成回复")
        self.send_btn.setFixedHeight(42)
        self.send_btn.setStyleSheet(btn_style(C_ACCENT, padding="10px 18px", radius=15))
        self.send_btn.clicked.connect(self._send_message)
        action_row.addWidget(self.send_btn)
        input_layout.addLayout(action_row)
        layout.addWidget(input_card)

    def eventFilter(self, obj, event):
        if obj is self.input_box and event.type() == QEvent.KeyPress:
            if event.key() in (Qt.Key_Return, Qt.Key_Enter) and event.modifiers() & Qt.ControlModifier:
                self._send_message()
                return True
        return super().eventFilter(obj, event)

    def load(self, persona_path: str, persona_name: str):
        self._persona_path = persona_path
        self._persona_name = persona_name
        self.page_title.setText(f"{persona_name} 的模拟对话")
        self.chat_log.clear()
        self._history = []

        try:
            raw = Path(persona_path).read_text(encoding="utf-8")
            lines = []
            for line in raw.split("\n"):
                stripped = line.strip()
                if stripped.startswith("#") and any(
                    kw in stripped for kw in ("人物画像", "生成时间", "数据来源", "====")
                ):
                    continue
                lines.append(line)
            self._system_prompt = "\n".join(lines).strip() + "\n\n" + CHAT_SYSTEM
        except Exception:
            self._system_prompt = f"你是{persona_name}，请以你的身份自然回复。\n\n{CHAT_SYSTEM}"

        self._clipboard_last = ""
        if self.clipboard_btn.isChecked():
            self.clipboard_btn.setChecked(False)
            self._update_clipboard_btn()

        self._append_chat("system", f"已加载人设「{persona_name}」，可以开始对话。")

    def _append_chat(self, role: str, text: str):
        now = datetime.now().strftime("%H:%M")
        if role == "you":
            align = "left"
            label = "对方"
            label_color = C_ACCENT2
            bubble = hex_rgba(C_ACCENT2, 18)
            border = hex_rgba(C_ACCENT2, 70)
        elif role == "persona":
            align = "right"
            label = self._persona_name
            label_color = C_ACCENT
            bubble = hex_rgba(C_ACCENT, 16)
            border = hex_rgba(C_ACCENT, 70)
        else:
            align = "center"
            label = "系统"
            label_color = C_SUBTEXT
            bubble = hex_rgba(C_CARD_ALT, 120)
            border = hex_rgba(C_SUBTEXT, 40)

        html = f"""
        <div style="text-align:{align}; margin:10px 0;">
            <div style="
                display:inline-block;
                min-width:120px;
                max-width:82%;
                background:{bubble};
                border:1px solid {border};
                border-radius:16px;
                padding:10px 14px;
            ">
                <div style="color:{label_color}; font-size:12px; font-weight:700;">
                    {label}
                    <span style="color:{C_INACTIVE}; font-size:11px; font-weight:400;">  {now}</span>
                </div>
                <div style="color:{C_TEXT}; white-space:pre-wrap; margin-top:4px;">{text}</div>
            </div>
        </div>
        """
        self.chat_log.append(html)
        self.chat_log.moveCursor(QTextCursor.End)

    def _send_message(self):
        text = self.input_box.toPlainText().strip()
        if not text or self._chat_thread is not None:
            return
        self.input_box.clear()
        self._send_as_user(text)

    def _send_as_user(self, text: str, from_clipboard: bool = False):
        prefix = "[剪贴板] " if from_clipboard else ""
        self._append_chat("you", f"{prefix}{text}")
        self._pending_user_msg = text
        self.send_btn.setText("正在生成…")
        self._set_inputs_enabled(False)

        self._chat_thread = ChatThread(self._system_prompt, text, list(self._history))
        self._chat_thread.reply_ready.connect(self._on_reply)
        self._chat_thread.error.connect(self._on_chat_error)
        self._chat_thread.start()

    def _on_reply(self, reply: str):
        self._append_chat("persona", reply)
        if hasattr(self, "_pending_user_msg"):
            self._history.append({"role": "user", "content": self._pending_user_msg})
            del self._pending_user_msg
        self._history.append({"role": "assistant", "content": reply})
        self._write_clipboard(reply)
        self._clipboard_last = reply
        self.send_btn.setText("发送并生成回复")
        self._set_inputs_enabled(True)
        self._chat_thread = None

    def _on_chat_error(self, err: str):
        self._append_chat("system", f"错误：{err}")
        self.send_btn.setText("发送并生成回复")
        self._set_inputs_enabled(True)
        self._chat_thread = None

    def _set_inputs_enabled(self, enabled: bool):
        self.send_btn.setEnabled(enabled)
        self.input_box.setEnabled(enabled)
        if not enabled:
            self.clipboard_btn.setEnabled(self.clipboard_btn.isChecked())
        else:
            self.clipboard_btn.setEnabled(True)

    def _toggle_clipboard(self):
        if self.clipboard_btn.isChecked():
            self._clipboard_last = self._read_clipboard()
            self._clipboard_timer.start()
        else:
            self._clipboard_timer.stop()
        self._update_clipboard_btn()

    def _update_clipboard_btn(self):
        if self.clipboard_btn.isChecked():
            self.clipboard_btn.setText("停止监听")
            self.clipboard_btn.setStyleSheet(btn_style(C_SUCCESS, padding="10px 16px", radius=14))
            self.mode_badge.setText("剪贴板监听中")
            self.mode_badge.setStyleSheet(
                badge_style(
                    bg=hex_rgba(C_SUCCESS, 24),
                    fg=C_TEXT,
                    border=hex_rgba(C_SUCCESS, 90),
                    padding="6px 12px",
                )
            )
        else:
            self.clipboard_btn.setText("开启剪贴板监听")
            self.clipboard_btn.setStyleSheet(btn_style(C_WARN, padding="10px 16px", radius=14))
            self.mode_badge.setText("普通输入模式")
            self.mode_badge.setStyleSheet(
                badge_style(
                    bg=hex_rgba(C_ACCENT2, 22),
                    fg=C_TEXT,
                    border=hex_rgba(C_ACCENT2, 80),
                    padding="6px 12px",
                )
            )

    def _poll_clipboard(self):
        if self._chat_thread is not None:
            return
        text = self._read_clipboard()
        if not text or text == self._clipboard_last:
            return
        self._clipboard_last = text
        self._send_as_user(text, from_clipboard=True)

    def _read_clipboard(self) -> str:
        return QApplication.clipboard().text().strip()

    def _write_clipboard(self, text: str):
        QApplication.clipboard().setText(text)

    def _clear_context(self):
        self._history = []
        self.chat_log.clear()
        self._append_chat("system", f"上下文已清空，人设「{self._persona_name}」已重新加载。")
