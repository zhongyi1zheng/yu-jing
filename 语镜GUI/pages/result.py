# -*- coding: utf-8 -*-
"""结果页 - 统计概览 + 人设文本 + 跳转聊天"""

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QApplication,
    QLabel,
    QPushButton,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
    QFrame,
)

from ..theme import (
    C_ACCENT,
    C_ACCENT2,
    C_CARD_ALT,
    C_SUBTEXT,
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
from ..widgets.stat_bar import StatBar


class ResultPage(QWidget):
    restart = pyqtSignal()
    chat_requested = pyqtSignal(str, str)

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 32, 36, 32)
        layout.setSpacing(18)

        top_row = QHBoxLayout()
        self.title_lbl = make_label("画像生成完成", 28, True)
        top_row.addWidget(self.title_lbl)
        top_row.addStretch()

        self.chat_btn = QPushButton("开始模拟对话")
        self.chat_btn.setFixedHeight(42)
        self.chat_btn.setStyleSheet(btn_style(C_ACCENT2, padding="10px 18px", radius=15))
        self.chat_btn.clicked.connect(self._on_chat)
        self.chat_btn.setVisible(False)
        top_row.addWidget(self.chat_btn)

        self.new_btn = QPushButton("分析新目标")
        self.new_btn.setFixedHeight(42)
        self.new_btn.setStyleSheet(btn_ghost_style(radius=15))
        self.new_btn.clicked.connect(self.restart.emit)
        top_row.addWidget(self.new_btn)
        layout.addLayout(top_row)
        layout.addWidget(make_divider())

        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 12, 0)
        left_layout.setSpacing(16)

        summary_card, summary_layout = make_card(
            "统计概览",
            "快速浏览这个人的发言节奏、内容密度和时间分布。",
            padding=(24, 22, 24, 24),
            variant="hero",
        )
        self.stats_grid = QVBoxLayout()
        self.stats_grid.setSpacing(10)
        summary_layout.addLayout(self.stats_grid)
        left_layout.addWidget(summary_card)

        words_card, words_layout = make_card("高频词", "常出现的词汇能帮助判断兴趣和表达主题。", padding=(24, 22, 24, 24))
        self.words_container = QVBoxLayout()
        self.words_container.setSpacing(10)
        words_layout.addLayout(self.words_container)
        left_layout.addWidget(words_card)

        emoji_card, emoji_layout = make_card("表情与语气", "用表情和语气细节判断这个人的聊天氛围。", padding=(24, 22, 24, 24))
        self.emoji_container = QVBoxLayout()
        self.emoji_container.setSpacing(8)
        emoji_layout.addLayout(self.emoji_container)
        left_layout.addWidget(emoji_card)
        left_layout.addStretch()

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(12, 0, 0, 0)
        right_layout.setSpacing(16)

        persona_card, persona_layout = make_card(
            "人物画像",
            "这是一份可以直接复用到 AI 角色扮演和模拟回复里的画像文本。",
            padding=(24, 22, 24, 24),
        )

        meta_row = QHBoxLayout()
        self.saved_badge = QLabel("已保存")
        self.saved_badge.setStyleSheet(
            badge_style(
                bg=hex_rgba(C_ACCENT, 22),
                fg=C_TEXT,
                border=hex_rgba(C_ACCENT, 90),
                padding="6px 12px",
            )
        )
        self.saved_badge.setFixedHeight(30)
        self.saved_badge.setAlignment(Qt.AlignCenter)
        meta_row.addWidget(self.saved_badge, alignment=Qt.AlignLeft)
        meta_row.addStretch()
        persona_layout.addLayout(meta_row)

        self.persona_box = QTextEdit()
        self.persona_box.setReadOnly(True)
        self.persona_box.setStyleSheet(textedit_style(radius=18, padding="16px 18px"))
        self.persona_box.setStyleSheet(
            self.persona_box.styleSheet() + f"QTextEdit {{ font-size: 13px; line-height: 1.85; }}"
        )
        persona_layout.addWidget(self.persona_box, 1)

        self.saved_lbl = make_label("", 11, color=C_SUBTEXT)
        self.saved_lbl.setWordWrap(True)
        persona_layout.addWidget(self.saved_lbl)

        action_row = QHBoxLayout()
        action_row.addStretch()
        copy_btn = QPushButton("复制到剪贴板")
        copy_btn.setFixedHeight(40)
        copy_btn.setStyleSheet(btn_ghost_style(C_ACCENT2, radius=14))
        copy_btn.clicked.connect(lambda: QApplication.clipboard().setText(self.persona_box.toPlainText()))
        action_row.addWidget(copy_btn)
        persona_layout.addLayout(action_row)
        right_layout.addWidget(persona_card, 1)

        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setSizes([360, 760])
        layout.addWidget(splitter, 1)

    def load(self, stats: dict, persona: str, saved_path: str, target_name: str):
        self._persona_path = saved_path
        self._target_name = target_name
        self.title_lbl.setText(f"{target_name} 的人物画像")
        self.chat_btn.setVisible(True)

        self._clear_layout(self.stats_grid)
        self._clear_layout(self.words_container)
        self._clear_layout(self.emoji_container)

        length_stats = stats.get("message_length", {})
        time_stats = stats.get("time_distribution", {})
        reply_stats = stats.get("reply_pattern", {})

        total = length_stats.get("total", "?")
        mean = length_stats.get("mean", "?")
        peak = time_stats.get("peak_hours", [])
        peak_str = " / ".join(f"{hour}点" for hour in peak[:3]) if peak else "暂无"
        gap = reply_stats.get("median_reply_gap_seconds")
        gap_str = f"{gap / 60:.1f} 分钟" if gap else "暂无"

        for label, value, color in [
            ("消息总数", f"{total} 条", C_ACCENT),
            ("平均长度", f"{mean} 字", C_ACCENT2),
            ("活跃时段", peak_str, C_ACCENT2),
            ("回复间隔", gap_str, C_WARN),
        ]:
            self.stats_grid.addWidget(StatBar(label, value, color))

        top_words = stats.get("top_words", [])[:10]
        if top_words:
            max_count = max(count for _, count in top_words) or 1
            for word, count in top_words:
                row = QWidget()
                row_layout = QHBoxLayout(row)
                row_layout.setContentsMargins(0, 0, 0, 0)
                row_layout.setSpacing(10)

                word_label = QLabel(word)
                word_label.setFixedWidth(92)
                word_label.setStyleSheet(f"color: {C_TEXT}; font-size: 13px;")

                bar_track = QFrame()
                bar_track.setFixedHeight(10)
                bar_track.setStyleSheet(
                    f"""
                    QFrame {{
                        background: {hex_rgba(C_CARD_ALT, 180)};
                        border: 1px solid {hex_rgba(C_ACCENT, 40)};
                        border-radius: 5px;
                    }}
                    """
                )
                bar_track_layout = QHBoxLayout(bar_track)
                bar_track_layout.setContentsMargins(0, 0, 0, 0)
                fill = QFrame()
                fill.setFixedHeight(8)
                fill.setFixedWidth(max(12, int(160 * count / max_count)))
                fill.setStyleSheet(
                    f"background: {hex_rgba(C_ACCENT, 200)}; border-radius: 4px;"
                )
                bar_track_layout.addWidget(fill, alignment=Qt.AlignLeft)

                count_label = QLabel(str(count))
                count_label.setStyleSheet(f"color: {C_SUBTEXT}; font-size: 12px;")

                row_layout.addWidget(word_label)
                row_layout.addWidget(bar_track, 1)
                row_layout.addWidget(count_label)
                self.words_container.addWidget(row)
        else:
            self.words_container.addWidget(make_label("暂无词频数据", color=C_SUBTEXT))

        emoji_stats = stats.get("emoji", {})
        top_emoji = emoji_stats.get("unicode_emoji", [])[:8]
        top_face = emoji_stats.get("qq_face", [])[:5]

        if top_emoji:
            emoji_row = QHBoxLayout()
            emoji_row.setSpacing(8)
            for emoji, count in top_emoji:
                chip = QLabel(f"{emoji} {count}")
                chip.setStyleSheet(
                    badge_style(
                        bg=hex_rgba(C_ACCENT2, 22),
                        fg=C_TEXT,
                        border=hex_rgba(C_ACCENT2, 80),
                        padding="6px 10px",
                    )
                )
                chip.setAlignment(Qt.AlignCenter)
                chip.setFixedHeight(32)
                emoji_row.addWidget(chip)
            emoji_row.addStretch()
            self.emoji_container.addLayout(emoji_row)

        if top_face:
            for face_name, face_count in top_face:
                label = QLabel(f"[{face_name}] × {face_count}")
                label.setStyleSheet(f"color: {C_SUBTEXT}; font-size: 12px;")
                self.emoji_container.addWidget(label)

        if not top_emoji and not top_face:
            self.emoji_container.addWidget(make_label("表情使用较少", color=C_SUBTEXT))

        self.persona_box.setPlainText(persona)
        self.saved_lbl.setText(f"保存位置：{saved_path}")

    def _clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear_layout(item.layout())

    def _on_chat(self):
        if hasattr(self, "_persona_path") and hasattr(self, "_target_name"):
            self.chat_requested.emit(self._persona_path, self._target_name)
