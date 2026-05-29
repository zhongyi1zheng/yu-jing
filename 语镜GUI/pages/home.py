# -*- coding: utf-8 -*-
"""首页 - 分析画像 / 模拟聊天"""

from pathlib import Path

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QScrollArea,
    QLineEdit,
    QComboBox,
    QFrame,
    QMessageBox,
)

from ..theme import (
    C_BG,
    C_CARD,
    C_CARD_ALT,
    C_BORDER,
    C_ACCENT,
    C_ACCENT2,
    C_SUCCESS,
    C_WARN,
    C_DANGER,
    C_TEXT,
    C_SUBTEXT,
    C_INACTIVE,
    C_MUTED,
    btn_style,
    btn_ghost_style,
    combo_style,
    input_style,
    list_style,
    make_label,
    make_card,
    make_divider,
    badge_style,
    hex_rgba,
)


class HomePage(QWidget):
    go_analyze = pyqtSignal()
    go_chat = pyqtSignal(str, str)

    def __init__(self):
        super().__init__()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(
            f"""
            QScrollArea {{
                background: {C_BG};
                border: none;
            }}
            QScrollArea > QWidget > QWidget {{
                background: transparent;
            }}
            """
        )

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(36, 32, 36, 32)
        layout.setSpacing(22)

        self._build_hero(layout)
        self._build_entry_cards(layout)
        self._build_bottom_area(layout)

        scroll.setWidget(content)
        outer.addWidget(scroll)
        self._refresh()

    def _build_hero(self, layout: QVBoxLayout):
        hero_card, hero_layout = make_card(variant="hero", padding=(28, 28, 28, 28))

        top_row = QHBoxLayout()
        top_row.setSpacing(12)

        badge = QLabel("Persona Response Studio")
        badge.setStyleSheet(
            badge_style(
                bg=hex_rgba(C_ACCENT, 34),
                fg=C_TEXT,
                border=hex_rgba(C_ACCENT, 100),
                padding="6px 12px",
            )
        )
        badge.setFixedHeight(30)
        badge.setAlignment(Qt.AlignCenter)
        top_row.addWidget(badge, alignment=Qt.AlignLeft)
        top_row.addStretch()

        status = QLabel("本地模型与 DeepSeek 双通道")
        status.setStyleSheet(
            badge_style(
                bg=hex_rgba(C_ACCENT2, 24),
                fg=C_MUTED,
                border=hex_rgba(C_ACCENT2, 90),
                padding="6px 12px",
            )
        )
        status.setAlignment(Qt.AlignCenter)
        status.setFixedHeight(30)
        top_row.addWidget(status, alignment=Qt.AlignRight)
        hero_layout.addLayout(top_row)

        title = QLabel("让聊天记录\n长成一个可复用的人设")
        title.setStyleSheet(
            f"color: {C_TEXT}; font-size: 34px; font-weight: 700; line-height: 1.18; background: transparent;"
        )
        hero_layout.addWidget(title)

        desc = QLabel(
            "连接 QQ 后导出会话，自动分析语言风格、关键词、活跃时段和回复节奏，"
            "最后生成可以直接拿来做 AI 模拟对话的人物画像。"
        )
        desc.setWordWrap(True)
        desc.setStyleSheet(
            f"color: {C_SUBTEXT}; font-size: 13px; line-height: 1.8; max-width: 760px; background: transparent;"
        )
        hero_layout.addWidget(desc)

        meta_row = QHBoxLayout()
        meta_row.setSpacing(10)
        for text, color in [
            ("1. 连接 QQ 服务", C_ACCENT),
            ("2. 导出聊天语料", C_ACCENT2),
            ("3. 生成人设与回复风格", C_SUCCESS),
        ]:
            chip = QLabel(text)
            chip.setStyleSheet(
                badge_style(
                    bg=hex_rgba(color, 20),
                    fg=C_TEXT,
                    border=hex_rgba(color, 80),
                    padding="7px 12px",
                )
            )
            chip.setAlignment(Qt.AlignCenter)
            chip.setFixedHeight(32)
            meta_row.addWidget(chip)
        meta_row.addStretch()
        hero_layout.addLayout(meta_row)

        action_row = QHBoxLayout()
        action_row.setSpacing(12)
        start_btn = QPushButton("开始生成画像")
        start_btn.setFixedHeight(44)
        start_btn.setStyleSheet(btn_style(C_ACCENT, padding="10px 22px", radius=16))
        start_btn.clicked.connect(self.go_analyze.emit)
        action_row.addWidget(start_btn)

        quick_chat_btn = QPushButton("使用已有画像聊天")
        quick_chat_btn.setFixedHeight(44)
        quick_chat_btn.setStyleSheet(btn_ghost_style(C_ACCENT2, radius=16, padding="10px 22px"))
        quick_chat_btn.clicked.connect(self._pick_persona)
        action_row.addWidget(quick_chat_btn)
        action_row.addStretch()
        hero_layout.addLayout(action_row)

        layout.addWidget(hero_card)

    def _build_entry_cards(self, layout: QVBoxLayout):
        row = QHBoxLayout()
        row.setSpacing(18)

        analyze_card, analyze_layout = make_card(
            "生成画像",
            "从真实聊天记录抽取语气、关键词和节奏，输出一份可复用的人设。",
            padding=(24, 22, 24, 24),
        )
        self._fill_feature_card(
            analyze_layout,
            accent=C_ACCENT,
            title="从聊天里提炼人格和表达方式",
            points=[
                "自动连接 NapCat / qq-chat-exporter",
                "支持好友会话与群成员分析",
                "生成画像后可直接进入模拟对话",
            ],
            button_text="进入分析流程",
            button_color=C_ACCENT,
            callback=self.go_analyze.emit,
        )
        row.addWidget(analyze_card, 1)

        chat_card, chat_layout = make_card(
            "模拟聊天",
            "读取已保存的人设，在一个更轻量的界面里直接测试回复风格。",
            padding=(24, 22, 24, 24),
        )
        self._fill_feature_card(
            chat_layout,
            accent=C_ACCENT2,
            title="拿现成画像直接聊",
            points=[
                "保留多轮上下文",
                "支持剪贴板监听快速回复",
                "适合做风格调试和效果验证",
            ],
            button_text="选择画像并聊天",
            button_color=C_ACCENT2,
            callback=self._pick_persona,
        )
        row.addWidget(chat_card, 1)

        layout.addLayout(row)

    def _fill_feature_card(self, layout, accent, title, points, button_text, button_color, callback):
        icon = QLabel("●")
        icon.setStyleSheet(f"color: {accent}; font-size: 28px; font-weight: 700;")
        layout.addWidget(icon, alignment=Qt.AlignLeft)

        head = QLabel(title)
        head.setWordWrap(True)
        head.setStyleSheet(f"color: {C_TEXT}; font-size: 20px; font-weight: 700;")
        layout.addWidget(head)

        for point in points:
            row = QHBoxLayout()
            row.setSpacing(10)
            dot = QLabel("•")
            dot.setStyleSheet(f"color: {accent}; font-size: 14px;")
            row.addWidget(dot, alignment=Qt.AlignTop)
            text = QLabel(point)
            text.setWordWrap(True)
            text.setStyleSheet(f"color: {C_SUBTEXT}; font-size: 13px; line-height: 1.7;")
            row.addWidget(text, 1)
            layout.addLayout(row)

        layout.addStretch()
        btn = QPushButton(button_text)
        btn.setFixedHeight(42)
        btn.setStyleSheet(btn_style(button_color, padding="10px 18px", radius=15))
        btn.clicked.connect(callback)
        layout.addWidget(btn)

    def _build_bottom_area(self, layout: QVBoxLayout):
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(18)

        list_card, list_layout = make_card(
            "已有画像",
            "双击或选中后可以直接进入模拟聊天。",
            padding=(24, 22, 24, 24),
        )
        list_head = QHBoxLayout()
        list_head.setSpacing(10)
        count_label = QLabel("本地角色库")
        count_label.setStyleSheet(f"color: {C_TEXT}; font-size: 18px; font-weight: 700;")
        list_head.addWidget(count_label)
        list_head.addStretch()
        self.persona_count = QLabel("0")
        self.persona_count.setAlignment(Qt.AlignCenter)
        self.persona_count.setFixedSize(34, 34)
        self.persona_count.setStyleSheet(
            badge_style(
                bg=hex_rgba(C_ACCENT, 24),
                fg=C_TEXT,
                border=hex_rgba(C_ACCENT, 90),
                padding="0px",
            )
        )
        list_head.addWidget(self.persona_count)
        list_layout.addLayout(list_head)

        self.persona_list = QListWidget()
        self.persona_list.setMinimumHeight(260)
        self.persona_list.setStyleSheet(list_style(item_height=52, selected=C_ACCENT2))
        self.persona_list.itemDoubleClicked.connect(self._on_persona_double_click)
        self.persona_list.itemSelectionChanged.connect(self._on_persona_selection_changed)
        list_layout.addWidget(self.persona_list)

        persona_actions = QHBoxLayout()
        persona_actions.setSpacing(10)
        refresh_btn = QPushButton("刷新列表")
        refresh_btn.setFixedHeight(40)
        refresh_btn.setStyleSheet(btn_ghost_style(C_ACCENT, radius=14))
        refresh_btn.clicked.connect(self._refresh)
        persona_actions.addWidget(refresh_btn)

        self.delete_persona_btn = QPushButton("删除画像")
        self.delete_persona_btn.setFixedHeight(40)
        self.delete_persona_btn.setStyleSheet(btn_ghost_style(C_DANGER, radius=14))
        self.delete_persona_btn.setEnabled(False)
        self.delete_persona_btn.clicked.connect(self._delete_selected_persona)
        persona_actions.addWidget(self.delete_persona_btn)

        self.open_persona_btn = QPushButton("进入模拟聊天")
        self.open_persona_btn.setFixedHeight(40)
        self.open_persona_btn.setStyleSheet(btn_style(C_ACCENT2, padding="10px 18px", radius=14))
        self.open_persona_btn.setEnabled(False)
        self.open_persona_btn.clicked.connect(self._pick_persona)
        persona_actions.addWidget(self.open_persona_btn)
        list_layout.addLayout(persona_actions)
        bottom_row.addWidget(list_card, 1)

        model_card, model_layout = make_card(
            "模型配置",
            "选择当前调用的模型通道，并在需要时填写 DeepSeek API Key。",
            padding=(24, 22, 24, 24),
        )

        model_title = QLabel("当前推理入口")
        model_title.setStyleSheet(f"color: {C_TEXT}; font-size: 18px; font-weight: 700;")
        model_layout.addWidget(model_title)

        self.model_combo = QComboBox()
        self.model_combo.addItems(["Ollama (llama3.2:3b)", "DeepSeek (deepseek-chat)"])
        self.model_combo.setStyleSheet(combo_style())
        self.model_combo.currentIndexChanged.connect(self._on_model_change)
        model_layout.addWidget(self.model_combo)

        self.api_key_input = QLineEdit()
        self.api_key_input.setPlaceholderText("输入 DeepSeek API Key，例如 sk-...")
        self.api_key_input.setEchoMode(QLineEdit.Password)
        self.api_key_input.setStyleSheet(input_style())
        self.api_key_input.textChanged.connect(self._on_api_key_change)
        model_layout.addWidget(self.api_key_input)

        self.api_status = make_label("", 11, color=C_SUBTEXT)
        self.api_status.setWordWrap(True)
        model_layout.addWidget(self.api_status)

        model_layout.addWidget(make_divider())

        tips_frame = QFrame()
        tips_frame.setStyleSheet(
            f"""
            QFrame {{
                background: {hex_rgba(C_ACCENT2, 14)};
                border: 1px solid {hex_rgba(C_ACCENT2, 65)};
                border-radius: 16px;
            }}
            """
        )
        tips_layout = QVBoxLayout(tips_frame)
        tips_layout.setContentsMargins(16, 14, 16, 14)
        tips_layout.setSpacing(8)
        tips_title = QLabel("建议")
        tips_title.setStyleSheet(f"color: {C_TEXT}; font-size: 13px; font-weight: 700;")
        tips_layout.addWidget(tips_title)
        for text in [
            "本地测试优先用 Ollama，速度更稳定。",
            "想要更强推理质量时再切到 DeepSeek。",
            "生成画像前，先确认聊天样本足够多会更准。",
        ]:
            hint = QLabel(f"• {text}")
            hint.setWordWrap(True)
            hint.setStyleSheet(f"color: {C_SUBTEXT}; font-size: 12px; line-height: 1.7;")
            tips_layout.addWidget(hint)
        model_layout.addWidget(tips_frame)
        model_layout.addStretch()
        bottom_row.addWidget(model_card, 1)

        layout.addLayout(bottom_row)

        from llm_client import get_provider, DEEPSEEK_API_KEY

        self.model_combo.blockSignals(True)
        self.model_combo.setCurrentIndex(0 if get_provider() == "ollama" else 1)
        self.model_combo.blockSignals(False)
        if DEEPSEEK_API_KEY:
            self.api_key_input.setText(DEEPSEEK_API_KEY)
        self._update_api_status()

    def _refresh(self):
        self.persona_list.clear()
        role_dir = Path(__file__).parent.parent.parent / "role"
        personas = sorted(role_dir.glob("人设_*.txt")) if role_dir.exists() else []

        self.persona_count.setText(str(len(personas)))

        if not personas:
            item = QListWidgetItem("还没有已生成的人设，先去跑一次画像分析。")
            item.setFlags(item.flags() & ~Qt.ItemIsSelectable)
            self.persona_list.addItem(item)
            self.open_persona_btn.setEnabled(False)
            self.delete_persona_btn.setEnabled(False)
            return

        for fp in personas:
            name = fp.stem.replace("人设_", "")
            item = QListWidgetItem(f"人物画像  ·  {name}")
            item.setData(Qt.UserRole, str(fp))
            self.persona_list.addItem(item)

        self.open_persona_btn.setEnabled(False)
        self.delete_persona_btn.setEnabled(False)

    def _on_persona_selection_changed(self):
        items = self.persona_list.selectedItems()
        has_persona = bool(items and items[0].data(Qt.UserRole))
        self.open_persona_btn.setEnabled(has_persona)
        self.delete_persona_btn.setEnabled(has_persona)

    def _on_persona_double_click(self):
        items = self.persona_list.selectedItems()
        if not items:
            return
        path = items[0].data(Qt.UserRole)
        if not path:
            return
        name = Path(path).stem.replace("人设_", "")
        self.go_chat.emit(path, name)

    def _delete_selected_persona(self):
        items = self.persona_list.selectedItems()
        if not items:
            return
        path = items[0].data(Qt.UserRole)
        if not path:
            return

        persona_path = Path(path)
        name = persona_path.stem.replace("人设_", "")
        reply = QMessageBox.question(
            self,
            "删除画像",
            f"确定要删除「{name}」的人设文件吗？\n\n{persona_path}",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        try:
            persona_path.unlink()
        except Exception as exc:
            QMessageBox.warning(self, "删除失败", f"删除人设文件时出错：\n{exc}")
            return

        self._refresh()

    def _pick_persona(self):
        items = self.persona_list.selectedItems()
        if not items and self.persona_list.count():
            first = self.persona_list.item(0)
            if first and first.data(Qt.UserRole):
                self.persona_list.setCurrentItem(first)
                items = [first]
        if not items:
            return
        path = items[0].data(Qt.UserRole)
        if not path:
            return
        name = Path(path).stem.replace("人设_", "")
        self.go_chat.emit(path, name)

    def _on_model_change(self, idx: int):
        from llm_client import set_provider

        set_provider("ollama" if idx == 0 else "deepseek")
        self._update_api_status()

    def _on_api_key_change(self, text: str):
        from llm_client import set_api_key

        set_api_key(text.strip())
        self._update_api_status()

    def _update_api_status(self):
        from llm_client import get_provider, DEEPSEEK_API_KEY

        if get_provider() == "ollama":
            self.api_key_input.setVisible(False)
            self.api_status.setText("当前使用本地 Ollama，无需 API Key。")
            self.api_status.setStyleSheet(f"color: {C_SUBTEXT}; font-size: 11px;")
        elif not DEEPSEEK_API_KEY:
            self.api_key_input.setVisible(True)
            self.api_status.setText("需要填写 DeepSeek API Key 后才能正常调用。")
            self.api_status.setStyleSheet(f"color: {C_WARN}; font-size: 11px;")
        else:
            self.api_key_input.setVisible(True)
            masked = (
                DEEPSEEK_API_KEY[:8] + "..." + DEEPSEEK_API_KEY[-4:]
                if len(DEEPSEEK_API_KEY) > 12
                else "***"
            )
            self.api_status.setText(f"DeepSeek Key 已载入：{masked}")
            self.api_status.setStyleSheet(f"color: {C_SUCCESS}; font-size: 11px;")
